# Microduck 深度技术报告：架构、控制栈与工程方法论

> 更新时间：2026-09-07

## 结论先行

- Microduck（`pollen-robotics/microduck`）是一个 25 cm / 800 g 双足机器人的"大脑"仓库：Rockchip RK3566 上跑 7 个 Rust daemon，50 Hz 控制环通过 ONNX 策略驱动 15 个 Dynamixel 舵机，策略训练在姊妹仓库 `microduck_rl`（MuJoCo + PPO + sim2real）完成后以 ONNX 形式加载。19 个 workspace crate 共约 9.7 万行 Rust，`updater`（OTA/回滚引擎）单个 crate 就占 2.18 万行，是全仓最大的单一系统。
- 系统架构的核心设计是"故障域隔离"：`robotd`（控制环）、`configd`/`updaterd`/`btd`（三个不依赖 `robotd` 存活的恢复通道）、`mediad`/`padd`（可替换的传输层）、`tofd`（只发布不消费的传感器）。所有服务通过 JSON-RPC 2.0 over Unix socket（NDJSON 分帧）通信，一套 API 同时喂给 app、console、gamepad 和脚本。
- OTA 更新走"整目录切换 + 签名验证 + 健康门 + 自动回滚"模型（`minisign` 签名、`releases/<ver>/` + `current` 符号链接原子切换），并叠加了自我审计能力：故障注入（`Faults`）编译进出厂二进制而非测试专用代码，覆盖率门槛曾经因为 shell pipefail 语义空转数周而不自知，仓库自己发现并修正了这个问题。
- 该项目最不寻常的地方是把"事故的因果叙事"当作一等工件系统性地写进 commit、配置注释、测试名和文档标题：336 条提交里 261 条非 merge 提交平均 body 长度 215.6 词，deploy 配置文件注释占比 78%–88%，全仓 27 处"用测试断言两份独立声明保持一致"的漂移守卫，且仓库自己批判并升级了这套模式的弱点。这套方法论里，"注释说 why 不说 what"和"每个非显然决策配一个测试"两条核心原则其实是 `CONTRIBUTING.md` 明文写下的规范，而非纯靠 review 传承的默契——只有 commit subject 的陈述句风格才是真正没有成文的部分。
- 对 FrontierLab 而言，可迁移的工程模式包括：漂移守卫测试的"先说明为什么不能消除重复、再用测试兜底"的推理顺序；故障注入编译进生产二进制而非 `#[cfg(test)]`；三级文档权威规则（行为 vs 文档、注释 vs 拥有页、文档 vs 文档）配合"机制归属表"治理文档漂移；以及把 ONNX/NPU/GStreamer 等外部运行时版本 pin 成 workspace metadata + 断言测试的模式，这对任何依赖多个外部二进制运行时的具身智能项目都直接适用。
- 遗留的开放问题：本环境无 Rust 工具链，测试通过率（声称 942 passing）与生产代码 unwrap/expect 精确数量均未能实测验证；仓库唯一一处把决策依据指向不可复现外部工件（`docs/ideas/autonomous_behavior.md` 引用一个 `claude.ai` 聊天产物链接）与其自身的文档治理规则相悖；姊妹仓库 `microduck_rl` 的训练侧工程规范未在本次分析范围内。

---

## 1. 项目定位与规模

**是什么。** Microduck 是仓库 README 自述的"the duck's brain"：一个约 25 cm、800 g 的双足机器人，由跑在 Rockchip RK3566 上的若干 daemon 驱动——50 Hz 控制环驱动 15 个舵机，处理无线电和摄像头，以及不把机器人变砖的更新机制（`README.md`）。策略训练在姊妹仓库 [`microduck_rl`](https://github.com/pollen-robotics/microduck_rl) 完成：MuJoCo + PPO + sim2real 配方，导出为本仓库加载的 ONNX 格式。

**硬件规格（事实，来自代码与文档）：**

| 项目 | 值 | 出处 |
|---|---|---|
| 主板 | Rockchip RK3566（Radxa Zero 3W） | `docs/design/robotd-design.md` 头部 |
| NPU | 0.8 TOPS，单核，INT8 | `docs/project/npu-bringup.md` |
| 舵机 | 15 × Dynamixel XL330，一条 UART，1 Mbps，Protocol v2 | `docs/design/robotd-design.md` §1.1 |
| IMU | `imu_to_dxl` v2 板，`id 200`，与舵机同总线同 `sync_read` | 同上 |
| 电池 | NP-F550，6.6 V 空 / 8.2 V 满（带载） | `docs/design/robotd-design.md` §3.2 |
| 控制频率 | 50 Hz（继承自原型在 Pi Zero 2W 上的选择，尚未在 Radxa 上重新测量） | `docs/design/robotd-design.md` §9.1 |
| ToF | VL53L5/8CX，8×8 深度矩阵，I²C，~90 KB 固件上传 | `docs/design/architecture.md` §1 |

**19 个 workspace crate 的 LOC 分布**（`find <crate> -name '*.rs' | xargs wc -l`，实测）：

| crate | LOC | 角色 |
|---|---:|---|
| `updater` | 21845 | OTA 引擎 + `updaterd`：验证、原子切换、健康门、回滚 |
| `robotctl` | 13421 | CLI，恢复路径工具，含大量 `monitor` 终端可视化代码 |
| `robotd` | 12278 | 控制环进程：socket、JSON-RPC、systemd、健康上报 |
| `mediad` | 6165 | 摄像头/麦克风、WebRTC、感知、远程网关 |
| `sounds` | 5889 | 语音合成、人格化音色、合唱谱 |
| `duck-ipc-proto` | 5643 | 线上协议：serde-only，无 tokio/http/crypto |
| `robotd-params` | 4944 | `robotd` 启动参数：schema、默认值、校验 |
| `btd` | 4309 | BLE GATT server，API 子集透传 |
| `configd` | 4071 | wifi、身份、gamepad 配对 |
| `duckctl` | 3310 | 笔记本经蓝牙直连机器人的客户端 |
| `duck-control` | 3268 | 机器人模型、总线、IMU、observation、policy、safety |
| `xtask` | 3139 | 打包/发布工具链，含 28 个漂移守卫测试 |
| `kinematics` | 1929 | MJCF 模型、正向运动学、头/手链 |
| `padd` | 1802 | 手柄 → intent |
| `tof` | 1464 | ToF 传感器 daemon |
| `duck-detect` | 1339 | NPU/ONNX 鸭子检测器 |
| `pet-detect` | 1038 | 摸头声学分类器 |
| `odometry` | 348 | 单支撑脚里程计 |
| `test-support` | 742 | 测试专用签名发布 fixture |

**活跃度（事实）：** 336 条提交（`git log --oneline`），横跨 2026-08-19 至 2026-09-07，约 3 周窗口。作者分布上，`git shortlog -sne` 显示 331/336 条来自两位核心作者的 4 个 name/email 组合（Pierre Rouanet 用 gmail + pollen-robotics 两个邮箱共 223 条，`apirrone`/Antoine Pirrone 共用一个邮箱共 108 条），外部贡献者仅 nityam（4 条）与 Steve Nguyen（1 条）。`.github/` 下只有 `workflows/`，无 PR/issue 模板、无 CODE_OF_CONDUCT、无 good-first-issue 类引导——对外部贡献者的门槛客观上很高，但并非无法逾越：nityam 的 4 条提交 subject 完全符合本仓库的 house style（如 `padd: refuse --hz 0 instead of dividing by it`），说明这套风格在 review 中被实际传授。

Rust 侧文档注释（`///` + `//!`）共 18440 行，对 96944 行代码约 19%；`docs/` 目录共 **29 个 Markdown 文件、12583 行**（`find docs -name '*.md' -exec cat {} + | wc -l`，实测），其中 `design/` 10 篇 6867 行、`project/` 9 篇 2488 行、`robot/` 7 篇 2920 行、`ideas/` 1 篇 107 行，另有两个顶层文档 `docs/README.md`（78 行）与 `docs/policy-manifest.md`（123 行）不属于上述四类。文档行数约为 Rust 代码行数的 13%。

## 2. 系统架构

**daemon 切分的核心原则是故障域隔离**，`docs/design/architecture.md` 明文陈述：七个 daemon 中，一个驱动机器人（`robotd`），三个是"即使 `robotd` 已死也要能用"的恢复路径（`configd`、`updaterd`、`btd`），其余是传输层和只发布不消费的传感器（`mediad`、`padd`、`tofd`）。

```mermaid
flowchart TB
    subgraph clients["客户端"]
        gamepad["gamepad"]
        phone["phone"]
        laptop["laptop / robotctl"]
        peer["远程 peer"]
        gh["GitHub Release"]
    end

    padd["padd\n手柄透传，不持有状态"]
    btd["btd\nBLE GATT，API 子集透传"]
    robotctl_c["robotctl\nCLI，恢复路径"]
    mediad["mediad\nWebRTC 网关 + 感知"]

    robotd["robotd\n50Hz 控制环\nrobot.* / robot.health"]
    configd["configd\nwifi / 身份 / 配对\nnet.* pad.* system.*"]
    updaterd["updaterd\n验证/切换/健康门/回滚\nupdate.*"]
    tofd["tofd\nToF 8x8 深度矩阵\n只发布不消费"]

    gamepad -- BLE/USB --> padd
    phone -- BLE --> btd
    laptop -- ssh/unix socket --> robotctl_c
    peer -- WebRTC --> mediad
    gh -- https --> updaterd

    padd -- "robot.* (notif)" --> robotd
    btd -- "robot.health / update.* / net.* / pad.* / system.*" --> robotd
    btd --> configd
    btd --> updaterd
    robotctl_c --> robotd
    robotctl_c --> configd
    robotctl_c --> updaterd
    mediad --> robotd
    mediad --> configd
    mediad --> updaterd

    tofd -. 发布 tof.stream .-> mediad
    tofd -. 发布 tof.stream .-> robotd

    robotd -- "Dynamixel bus 1Mbps" --> servos["15 servos + IMU\n/dev/ttyS2"]
    configd -- "D-Bus" --> nm["NetworkManager / BlueZ"]
    updaterd -- "systemctl restart, 健康探测" --> robotd
```

**服务职责表**（`docs/design/architecture.md` 表格核对）：

| service | 职责 | 监听 | 对外依赖 |
|---|---|---|---|
| `robotd` | 电机控制、感知、策略、安全、`robot.health` | `/run/robotd.sock` | Dynamixel 总线 |
| `configd` | wifi、机器人身份/命名、配对 PIN、手柄绑定、重启 | `/run/configd.sock` | BlueZ、NetworkManager（D-Bus） |
| `updaterd` | 发布：验证、安装、切换、健康门、回滚 | `/run/updaterd.sock` | GitHub Releases、`systemctl`、`robotd` |
| `btd` | 无自有状态——BLE 透传 API 子集 | 一个 BLE GATT service | `robotd`、`configd`、`updaterd`（不含 `padd`/`tofd`，窄带无线承不住其数据流） |
| `padd` | 无自有状态——手柄透传，服务一个原始输入 tap | `/run/padd/pad.sock`（仅 `pad.input`） | `/run/robotd.sock` |
| `mediad` | 摄像头/音频管线；WebRTC 透传与远程前门 | TCP `:8080`（console）/`:8443`（signalling），无自有 unix socket | `robotd`、`configd`、`updaterd` |
| `tofd` | 头部 ToF 传感器：发布 8×8 深度矩阵，不读任何人 | `/run/tofd/tof.sock`（`tof.stream`） | HAT 的 I²C 总线 |
| `robotctl` | 无自有状态——CLI，必须在故障机器人上能用的工具 | — | 上述每个 socket |

**协议：JSON-RPC 2.0 over Unix socket，NDJSON 分帧。** `duck-ipc-proto/src/lib.rs` 头部声明这是有意选择——依赖只留在 serde/serde\_json/semver，包括恢复路径上的服务，所以这里不能引入 http、tar、crypto 或异步运行时。两个消息家族直接映射到语义：

```jsonc
// 连续意图：notification，无 id，无回复，last-writer-wins
{"jsonrpc":"2.0","method":"robot.move","params":{"vx":0.2,"vy":0.0,"vyaw":0.4}}
// 离散请求：request，有回复
{"jsonrpc":"2.0","id":7,"method":"robot.stop"}
```

`API_VERSION` 是一个只报告不拒绝的握手号：`duck-ipc-proto/src/lib.rs:33-50` 记录了一次自我纠错——`updaterd` 曾在 `hello` 握手时对版本号做精确 `!=` 拒绝，但真正会打断对端的从来不是版本号不同，而是"某个具体方法路由不到"或"某个参数形状变了"，而这两者本就会各自在被调用时报错。于是握手不再拒绝任何人，差异只是被记录进日志，拒绝权收窄到 `METHOD_NOT_FOUND`（命名具体方法）和 `INVALID_PARAMS`（命名具体字段，因为每个 params 类型都拒绝未知字段）。

**启动/重启顺序：** `docs/design/restart-order.md` 是这一顺序的唯一权威（"三份不同文档给出过三种不同答案"促使这篇文档诞生）。七个 daemon 中五个（`robotd`、`configd`、`padd`、`mediad`、`tofd`）在更新过程中被直接重启；`updaterd` 与 `btd` 从不在更新中被重启——前者是执行更新的进程本身，后者可能是更新传输经过的通道——而是在回复发出约 5 秒后通过 systemd transient timer 各自重启（`RESTART_AFTER_REPLYING`）。还存在第八个单元 `robot-boot-check.service`，它不是这七个 daemon 之一，且更新过程绝不能重启它：它负责判断启动的发布版本是否成功起来，若否则交给 `robot-rescue`；如果在更新中途重启它，就会拿正在合法重启的 daemon 去做判断,产生误报。

## 3. 控制环与运动控制

**一个进程、一条串行总线、一个 50 Hz 循环。** `robotd` 是全系统唯一能碰机器人的进程（`docs/design/robotd-design.md`）。每个 tick 在一次事务里读完总线上全部 16 个设备（15 个舵机 + IMU），决定 15 个关节目标，再写回去；其他一切——客户端、健康、telemetry——都挂在这个循环上而永远不能阻塞它。

```text
read()          一次 sync_read · IMU 板 + 15 舵机 · 寄存器 124–136
decide          observation → policy → targets → clamp
write()         一次 sync_write · 目标位置
publish         atomics 总是发；state frame 仅在有订阅者时发

每 1 秒        slow_sensors() · 寄存器 144–146 · 电压 + 温度
```

**数据流**（`robotd/src/main.rs` 与 `duck-control` 的分工，参见 `docs/design/robotd-design.md` §1.4）：

```text
Dynamixel bus
   │  一次 sync_read：IMU 板 + 15 舵机
   ▼
Sensors ──────┬──────────────► safety.observe ──► fallen?（去抖 0.2s）
joints, IMU   │
              ▼
       Observation::build ◄── Command ◄── gate(deadman) ◄── intent snapshot
              │  [f32; 61]
              ▼
       Policy::infer ── roulade > kick > ground pick > sit/rise >
              │          stand(按|twist|,或强制) > walk
              │  [f32; 14] —— 嘴部排除
              ▼
       home pose + scale × action ──► head/legs 一阶低通
              │  [f64; 15] 提议目标
              ▼
   safety.apply（唯一持有 RobotIo）
   · 拒绝非有限值 · clamp 到执行器范围 · 不做倒地门（只报告）
              │  sync_write 目标位置
              ▼
   Dynamixel bus
```

**Observation 编码是从原型 `control_step` 逆向读出来的、非猜测的固定布局**：`obs[1,61] → actions[1,14]`，涵盖 walking / standing / ground pick / ball kick / sit 五个技能验证过。

```
[ gyro(3) | projected_gravity(3) | joint_pos(14) | joint_vel(14) | last_action(14) | command(13) ]
                                                                    command = vel(3) + head(4) + body(6)
```

三个"看起来合理但是错的"细节被文档专门记录（`docs/design/robotd-design.md` §2.2）：全零 body 是训练时的名义编码而非占位符（x/y/yaw 硬编码为零）；head target 随 command 一起进入 observation，不能在 policy 输出上再叠加一次（"don't double-add it here"）；body 三元组顺序是 `z, roll, pitch` 而非 `z, pitch, roll`——交换后两者会让机器人前倾时侧倾。

**ONNX 策略推理嵌入方式：** `ort` 在 ONNX Runtime 缺失时会在 `setup_api` 内部 `expect`，这条路径可以从任何 API 调用触达且无法被捕获为普通错误——放任不管会杀死控制线程，导致健康检查永远报"循环从未完成一个周期"，看起来像卡死而不是缺库。`policy::ensure_runtime` 因此在 `ort` 被触碰之前，用与 `ort` 相同的 loader 和搜索规则主动探测 dylib 是否存在，把这条路径转成普通错误。ONNX Runtime 本身是**板载先决条件**，由 `scripts/install.sh` 安装,而非随发布包出货——它变化远慢于 daemon,~20MB 塞进每次更新没有意义。每个策略网络在**加载时**校验 observation 宽度和 action 数量（必须 61 输入/14 输出），而非在推理时才发现。

**舵机总线管理：** 15 个 XL330 舵机 + `imu_to_dxl` v2 板共享一条 UART（`/dev/ttyS2`，1 Mbps，Dynamixel Protocol v2），`robotd/src/main.rs` 的 `duck_control::bus::DynamixelIo` 通过 `TIOCEXCL` 争抢独占权，但因为 `robotd.service` 以 root 运行，这个 flag 挡不住第二个 root 进程——因此排他性是"约定"而非"强制"，每个潜在争抢者都被专门排除：`robotd init` 需要daemon先停;`serial-getty@ttyS2` 被 `scripts/setup-board.sh` 主动 mask；原型运行时与 `robotd` 之间用 systemd `Conflicts=` 互斥。EEPROM 寄存器在启动时被断言并修正（`return_delay_time=0` 尤其关键——出厂默认 250 会让 16 个设备每 tick 消耗 8 ms，占 40% 预算）。

**安全机制（结构性而非约定性）：** `safety` 持有唯一的 `RobotIo` 写句柄，任何策略和客户端都拿不到——这是编译器强制的不变量而非约定（`docs/design/robotd-design.md` §2.4）。两条无条件规则：非有限值直接拒绝（不是 clamp）；目标始终被 clamp 到执行器物理行程内。**倒地判定是报告而非规则**：每 tick 计算、去抖 0.2s、发布，但**不 gate 任何调用**——倒地的机器人仍可被 enable/init/驱动/发技能，因为倒地恰恰是最需要这些调用生效的时刻；早期版本有一个 `fall_limp` 门和一个 `fall_recover` 自动起立逻辑,都被移除,理由是"一个恢复流程必须绕过才能工作的安全规则,就不是安全规则"。**倾倒被当作第三种独立事件处理**：`limp_fall` 检测器工作在角速度（`ġ = −ω × g`，直接来自陀螺仪）而非位置上，外推约 0.3 秒预判即将倒地，触发后让机器人 limp 跟随关节下落、等待陀螺仪静止、再用约 1 秒斜坡回到站姿——目的不是缓冲落地本身,而是让起立策略面对一个静止且姿态已知的机器人,而非一个还在挣扎的机器人。

**里程计：** `odometry::Odometry::alpha()` 每 tick 用该 tick 已经读到的关节位置和 IMU 四元数步进一次,基于单支撑脚接触假设、通过 `kinematics` 的正向运动学得到躯干世界位姿。无磁力计、无漂移修正,是纯相对运动估计。有趣的是"不做里程计"这个决策曾被推翻——不是因为算力问题(每 tick 只多两次运动链求值,零总线开销),而是因为最初"没人读这个结果"，直到 `robotctl monitor` 的路径图需要它。

## 4. RL 策略部署链路

**Manifest schema（`docs/policy-manifest.md`，schema 2）：** 一份 `manifest.json` 用一套字段同时描述两种形态——单策略仓库（`<user>/microduck-<name>`，一个 `policy.onnx`）和官方全集（`pollen-robotics/microduck-policies`，9 个文件，字段在 `policies[]` 下逐条重复）。`kind` 轴决定策略如何结束：`episodic`（跑 `duration_s` 后自动收尾，成为技能）、`perpetual`（跑到被显式打断，成为某个 slot 的步态）、`scripted`（episodic 但可中途被打断，如 sit↔stand）。`command.encoding` 轴决定 daemon 怎么喂它：`constant`（固定 twist）、`phase`（余弦相位编码，用于 ground pick）、`posture_flag`（单个位表示 sit/stand）。只有 constant-command 的 episodic 策略能作为通用一次性技能被任何人上传；`phase`/`posture_flag` 策略会被 `policy add` 拒绝，只能走 `policy load <slot>` 这条专属通道。

**HF Hub 分发与三种 origin：** `docs/design/policy-channel-design.md` §2 把每个 slot（`walk`/`stand`/`sitstand`/`ground_pick`/`kick_left`/`kick_right`/`roulade`）的填充来源分为三类：

| origin | 来自 | 溯源 | 签名 | 自动更新 | reset 目标 |
|---|---|---|---|---|---|
| official | `policies` component | manifest, semver | 是 | 是（按 `auto_apply`） | **是** |
| community | 任意其他 HF 仓库 | repo + revision + commit sha | 否 | 否——只报告 | 否 |
| local | 板上路径 | 无 | 否 | 否——不可知 | 否 |

Origin 由 HF org 名决定（`pollen-robotics/*` 是 official，其余都是 community），是一个常量而非配置项——"能被告知信任哪个 org 的机器人，其 official 徽章就没有意义"。**签名验证对 community 策略被有意豁免**：每个其他 artifact 都要过签名校验，这是唯一例外，理由是策略不是二进制——`robotd` 持有总线唯一写句柄、关节 clamp、跌倒→limp 反射和 intent 死人开关，加上 `obs[1,61] → actions[1,14]` 形状门会在机器人静止时拒绝形状错误的图。这个 sandbox 才是边界，签名不是。

**多策略切换的实时性：** `robot.setMode` 本来就会在运行中的 50 Hz 循环下换掉所有 ONNX session，`policy load` 是这条路径的窄范围版本。关键区分是"这次改变是否触及正在驱动机器人的那个网络"——循环会改变和"上一 tick 实际驱动的那个网络"的已解析路径做比较：未变则原地换入（携带旧网络的座位/技能/滤波器状态），已变则先归位再换入。一次**已经为真的请求不做任何事**：重置一个没人覆盖过的 slot，或加载一个 slot 已经在跑的文件，回答"已接受但未排队任何工作"——否则 `policy reset` 在未被触碰的机器人上会把它送回归位、重载七个网络、再回到原来的状态，读起来像一次故障。

**Observation 的 sim-real 对齐契约：** 这是整条链路里 sim2real gap 被最显式治理的一环。`docs/design/robotd-design.md` §2.2 明确 observation 布局是从原型 `control_step` 的实现里逆向读出来的而非推理猜测的，并特别标注三处"个别看都合理、放一起就错"的细节（见第 3 节）。`docs/design/app-path-design.md` 和 `docs/design/policy-channel-design.md` 都使用 **可信度标注**：章节级 `· **measured**` 后缀区分"在真实 Radxa Zero 3W 上验证过的事实"与"尚未验证的推理"，`docs/design/remote-access-design.md` 用的是更强的说法——"通过探测而非阅读文档确立"（`established ... by probing them rather than by reading about them`），并在正文里点名纠正了另一篇文档（`docs/design/remote-webrtc.md` §7）的一处错误声明。这种"标注哪些是测出来的、哪些是推出来的"的写法在全仓 `docs/` 里出现 41 次（`measured` 关键词命中数），是这个仓库对 sim-real gap 和"设计文档 vs 实测"两种不确定性来源做出的显式区分。

**故障降级路径：** 一个 community/local 覆盖在下一次启动时失败（文件被删、库被清、板子被重刷但配置保留），会回退到该 slot 的 official 默认值并报告 **degraded**（命名具体文件），而不是像 official 策略加载失败那样报告 **unhealthy**——因为一个缺失的覆盖是板子的属性，不是被 gate 的这次发布造成的，回滚发布并不能修复它，只会白白消耗 boot counter。这是 §5 明确写下的规则，直接服务于"不能让健康门因为一个它本来管不了的原因去回滚一次正确的发布"。

## 5. 感知与媒体

**NPU 检测：** RK3566 的 0.8 TOPS 单核 INT8 NPU 上跑一个训练自姊妹仓库 [`duck_detector`](https://github.com/pollen-robotics/duck_detector) 的鸭子探测器（`docs/project/npu-bringup.md`）。首个模型是 `yolo11n` @320×320、单类、150 帧训练、held-out session 上 mAP50 0.976，INT8 量化后 3.9 MB，与浮点模型相比保留 2/2 检测、95% 框重叠。两个关键工程决策：`dlopen` 而非静态链接 `librknnrt.so`（厂商 blob 不在任何 Debian 套件里，静态链接会破坏 CI 交叉编译，`robotd` 对 ONNX Runtime 用的是同一手法）；量化输出去量化交给 `rknn_outputs_get` 而不是自己在解码器里搬 scale/zero-point,避免"悄悄算错一次"。**Numbers（Radxa Zero 3W 实测，paced 2 Hz）**：driver/runtime 0.9.8/2.3.2，延迟 p50/p95 25.7ms/58.4ms，每帧 CPU 20.7ms（这个数字**不是** NPU 的成本，而是包含了 CPU 侧的 letterbox 缩放，两者是否重叠尚未查清）。**尚未打通的一环**：`mediad` 已经有一个原始 NV12 分支专门为此存在（`docs/design/architecture.md` §5.3），但没有 IPC 暴露它，导致采集数据集必须先停掉 `mediad` 才能拿到摄像头。

**WebRTC 推流：** `mediad` 是媒体流水线 + 远程网关的合体（6165 行，全仓第二大服务）。`mediad/Cargo.toml` 给每个非显然依赖都写了引入理由，长度 3-8 行不等（`axum` 8 行在 27-34，`eventsource-stream` 3 行在 42-44）：`axum`（`default-features = false`，只服务一个 GET 路由）被否决的替代方案是手写约 60 行 HTTP/1.1 响应器，理由是"`hyper` 是这个语言里被阅读最多的那个 parser 实现"且已在 `Cargo.lock` 里（`updater` 也用它做测试镜像）；`eventsource-stream` 被否决的替代方案是手写 SSE 帧解析，理由是"60 行里必有一行是 bug：一个 `data:` 恰好跨两次 TCP 读取被切开"。`docs/design/webrtc-console.md` 记录了控制台从"能证明 WebRTC 能工作"演进到"一个真正的客户端"的六个具体缺陷（需要 `python3 -m http.server`、URL 手打、注释块大半是警告、只暴露协议不暴露机器人语义、没有随发布出货、无法说出连到了哪台机器人）。数据通道分两条：`teleop`（unreliable，承载连续 intent）与 `control`（reliable，承载离散请求）——这个划分直接源自消息家族本身，不需要谁去记住规则。

**ToF：** VL53L5/8CX 8×8 深度矩阵，独立 daemon `tofd`，只发布不消费，被 `mediad` 和 `robotd` 两方读取但从不读任何人。之所以从 `mediad` 拆出来独立成 daemon 而非塞进媒体管线：芯片上电要上传 ~90KB 固件耗时数秒，总线与音频编解码器共享，且大多数鸭子根本没装这个传感器——为它写一个重试循环不该待在持有电机的进程里。控制环完全不读深度,因此拆出来零成本。

**音频：** `sounds/`（5889 行）是语音合成、人格化音色和合唱谱三者的合体，语音在 `robotd/src/sound.rs` 里以一个 `aplay` 子进程实现——新声音直接杀死旧声音,因为编解码器的 PCM 是独占的。`pet-detect/`（1038 行）是一个约 20KB 的 CNN,吃 40-band log-mel 窗、跑在板载麦克风上,独立 worker 线程,用于摸头检测。`robotd/src/chorale.rs` 让多只鸭子合唱一首曲子:最低 id 的鸭子当指挥,指挥拥有座位分配权,`btd` 只负责搬运 BLE beacon,不做任何决策。这四个子系统（`robotd/src/sound.rs`、`robotd/src/theremin.rs`、`robotd/src/chorale.rs`、`pet-detect/`）共享一个特征：都挂在 50Hz tick 上、都不能阻塞它、都只能通过循环已经在仲裁的 intent 触达总线——且刻意**没有**设计文档，`docs/design/robotd-design.md` §4.5 明确这是规则生效而非缺口："一个服务只有当第二个读者不得不从代码反推其契约时才值得有一篇设计文档,这些子系统各自只有一个实现和一个消费者,决策足够局部,可以留在模块头里"。

**BLE/gamepad 输入：** `padd` 读 `gilrs`,把手柄输入变成 intent 发到 `robotd` 的 socket,独立成 crate 是为了让手柄依赖栈远离 `robotctl`(那个必须在故障机器人上也能工作的工具)。它在板上是无特权用户,只有 `input` 和 `robot` group 成员身份——手柄配对因此归属 `configd` 而非 `padd`,因为绑定设备需要 root 和 BlueZ,一个持有它们的 `padd` 就不再是在锻炼"app 将来会用的那套 API"了。BLE 侧,`btd` 是纯透传:配对/命名/wifi/更新触发通过 `configd`/`updaterd` 的 API 子集经 BLE GATT 转发,`btd` 自己不持有任何状态。

## 6. OTA 更新与可靠性

**为什么是 `updater` 21.8k 行——全仓最大的单一系统。** `docs/design/updater-design.md` 开篇即说明动机：更新引擎必须先于走路能力做好,因为"auto-rollback 只有在 `robot.health` 真正有意义时才有意义",而它曾经只意味着"控制循环 tick 过一次",所以此前所有回滚测试都是在测一个占位符。

**签名回滚模型：** 每次发布是 `/opt/robot/daemon/releases/<version>/` 下的一整个目录；`updaterd` 验证其 minisign 签名,移动 `current` 符号链接,重启相应单元,再问 `robotd` 是否健康——不健康则自动把旧发布放回去。三层结构性设计决策（`docs/design/updater-design.md` §3 决策表）：更新粒度是"应用层"而非 A/B 镶像（OS 是静态的,只有 daemon+model 变化,A/B 是过度设计）；传输是机器人主动从 CDN 拉取而非手机推送（大 payload 永不经过 BLE）；托管拆成两处——daemon 走 GitHub Releases,模型走 HF Hub,各自落在天然归属的地方。

**健康门与三态判定：** `robot.health` 区分 **healthy / degraded / unhealthy**,且只有前两者能进入更新系统的判定——只有"一次发布能被归咎的条件"才允许影响 healthy/degraded,其余(电池电量、电机温度、总线/IMU 计数器)永远只是描述,不能触发自动决策。理由写得很直接:如果电量能 gate,一个在低电量下更新的机器人会回滚发布,然后拿同样的低电量去判断替换版本,陷入"无法更新直到有人搞清楚为什么"的死循环。

**故障注入编译进出厂二进制：** `updater/src/faults.rs` 头部写明理由——"回滚是最可能被悄悄弄坏的功能,因为它只在别的东西已经出错时才运行",于是把"回滚大概能用"从一句猜测变成一条 CI 断言。`Faults` 结构体有 8 个字段（`corrupt_artifact`、`fail_post_hook`、`fail_health`、`hang_health`、`abort_after_swap`、`simulate_disk_full`、`fail_rollback`、`fail_rollback_apply`),每个都在源码注释里写明"必须产生什么后果"。`abort_after_swap` 用来证明符号链接切换中途 `kill -9` 依然留下一致状态；`fail_rollback` 与 `fail_rollback_apply` 是两条不同的失败路径——前者是回滚本身失败(更差的情形:更新失败且恢复也失败),后者是"apply 动作在回滚过程中失败但符号链接切换成功"(机器人已经回到已知良好发布,只是某个单元没重启成功)。这些 fault 是**编译进去的**,不是 `#[cfg(test)]`,因此同一个出货二进体可以在台架机器人上被显式注入故障并验证。

**防砖设计的多层结构：** `updaterd` 与 `btd` 是恢复路径的两大支柱,`docs/design/updater-design.md` §4.1 明确它们必须在 `robotd` 崩溃、crash-loop 或缺失时依然能启动、运行、被完整使用——"如果它们只在机器人健康时才能工作,那客户端真正需要它们的那个场景恰恰是它们不工作的场景"。这条不变量靠三件事实现:对 `robotd` 无 systemd 依赖;每个进 `robotd` 的 IPC 调用都是可选且有超时的;degraded-mode 语义(`robotd` 挂了时,"是否安全重启"这类检查有明确的降级答案而不是挂起)。**边界之外还有第二层网**:`updaterd` 自己也可能坏掉——例如新版本拒绝板上已有的 `updater.toml`——所以先做"自检"(读取配置、构造引擎、在 recovery 逻辑跑之前就退出的只读模式),失败就在无需重启的情况下便宜地回滚;再加一层"启动时净"——一个独立于 `updaterd` 之外的定时器,启动三分钟后检查发布是否真正带起了 daemon,若没有就把 `current` 换回 golden——这一层必须活在 `updaterd` 进程之外,因为它存在的理由恰恰是"`updaterd` 自己起不来"这种情形,那时 `recover_on_start` 和下面的 boot counter 都已经不可达了。

**为什么是 21.8k 行,而不是一个更小的引擎——覆盖率与自我审计。** `updater` 单 crate 测试数 363(对 21845 行,测试/代码比 16.6‰,是全仓第二高,仅次于 `xtask` 的 17.2‰)。更值得记录的是 CI 覆盖率门槛自己出过一次事故并被写进注释:`COVERAGE_FLOOR` 从 72 降到 70 的那次提交自曝——"72 是在真实数字被引用为约 77% 时写下的;实际行覆盖率至少从 8 月起就一直是 71%,所以门槛一直高于真实数字,理论上每次跑都该是红的。没有一次红,是因为 `--fail-under-lines` 的退出状态被丢弃了——default shell 的 `run:` 块是不带 `pipefail` 的 `bash -e`,管道状态取的是 `tee` 的"。这条覆盖率门槛因此空转了数周而未被发现,直到有人发现根因并加上 `set -o pipefail`。这次自我修正本身就是"故障注入""漂移守卫"之外第三种韧性机制的样本——对监控/守卫机制本身的正确性做审计。同一段注释还顺带解释了一个相邻决策：为什么不插桩跑一遍 base 分支来做覆盖率对比——那会让最慢的 job 耗时翻倍。CI 时间预算在这个仓库里是显式的设计约束而非事后考虑（见 §7.6），覆盖率门槛的形态（ratchet 而非 target、单次跑而非 base 对比）是这个约束的直接产物。

## 7. 工程实践：把事故写进代码

这是 Microduck 最不寻常的地方:它把"事故的因果叙事"当作一等工件,系统性地写进 commit subject、配置注释、测试名和文档标题里,而不是写进外部的 postmortem 系统。以下按证据强度分层陈述,已核实的用事实语气,未能复核或降级的明确标注。

### 7.1 Commit 风格:陈述句主导,但并非纯靠默契

261 条非 merge 实质提交(`git log --format='%s' --no-merges | wc -l`)中,以 Add/Fix/Update/Remove 起头的命令式仅 6 条,含逗号从句的占 54.8%(143 条),平均长度 59.9 字符。样本:"A live code held the robot for five minutes with no way past it""Four writers share robotd.toml, and two of them staged into the same file"。但如果把作用域前缀(`docs:`、`mediad:` 等)也算进"结构化"的一部分,97 条(37%)带这类前缀,命令式动词开头的也有约 10%(26 条,如 `padd: refuse --hz 0 instead of dividing by it`)——准确的描述是"陈述句主导、命令式约一成、作用域前缀近四成",不是"命令式几乎不存在"。

**这套 craft 的核心两条其实是成文的**,写在 `CONTRIBUTING.md:121-123`:"**Comments say why, not what.** The reason a thing is the way it is outlives the code." 和 "**Every non-obvious decision gets a test**, and the test's comment says which failure it exists to prevent." 后者不是标语——1265 个 `#[test]`/`#[tokio::test]` 里有 1096 个(87%)前面紧跟 `///` 文档注释,这正是"测试名是陈述句"能落地的机制:名字是索引,注释才是那句"它防的是哪次失败"。全仓关于 commit 的成文规定实际有两处,而非一处:`CONTRIBUTING.md:126` 和 `docs/project/slice-2-bringup.md:157`("Commit trailer is `Assisted-by: Claude:claude-opus-5`. Never `Co-Authored-By`.")——后者甚至把模型 ID 写进了规定里。真正没有成文的只有 commit **subject** 的陈述句风格这一项,靠 review 传承(nityam 4 条外部提交完全符合 house style 是唯一间接证据,无法确认是否存在被要求重写 message 的 PR——见第 9 节)。

Commit body 是微型设计文档:平均 215.6 词,137 条(52.5%)超过 200 词,最长 769 词。存在一种独立体裁"Correction:"——专门撤回自己此前写下的错误论断,可以不含功能代码变更。commit `2fce03a`("Correction: robot.loadPolicy does not persist, and I said it did")只改了两处路由注释和一篇设计文档,正文写:"the section I added yesterday attributed it to the method, and built an argument on top of it... The opposite is true。"

AI 协作被形式化披露且带模型指纹:336 条提交中 164 条含 `Assisted-by:` trailer,精确到模型 ID 和推理档位——`Claude:claude-opus-5[1m]` 122 条、`claude-opus-5` 35 条、外部工具追加同行如 `[1m] shellcheck` 6 条、`claude-opus-5 ffprobe` 1 条。这是自定 trailer 而非借用 `Co-Authored-By:`,把 AI 定位为工具而非共同作者。

### 7.2 配置注释:把事故写进"为什么这样做",连"不这样做"也写

根 `Cargo.toml` 98 行里 58 行(59%)是注释。四个 `[workspace.metadata.*]` 块(`onnxruntime`、`rknpu`、`policies`、`gst-plugins`)每一个都带事故叙事且交叉引用:

```toml
# ONNX Runtime, which robotd dlopens to run a policy. One source of truth: `xtask package`
# bakes these into the release's preinstall hook, and a test asserts scripts/setup-board.sh
# agrees with them. Two copies drifting apart is exactly how a board ended up with 1.20.1
# against an `ort` that panics below 1.23.
[workspace.metadata.onnxruntime]
floor  = "1.23"
target = "1.28.0"
```

`rknpu` 块写"Same shape as the ONNX Runtime pin above and for the same reason";`gst-plugins` 块写"One source of truth, for the same reason ... above is one"并复述同一次事故。连"不做某个配置"也要记录理由:根 `Cargo.toml` 末尾解释为什么没有自定义 `[profile.release]`——`strip = true` 会移除符号表,把 journald 里的 panic backtrace 变成裸地址,"而那恰恰是你在无法挂调试器的机器人上排查时需要的东西";`rust-version = "1.89"` 的注释点明是为了 `File::try_lock`,且是为了让老工具链的队友看到"requires rustc 1.89"而不是一个方法不存在的错误。

`deploy/robotd.toml` 注释密度 85%(355/416 行),直接记录了一次舰队级事故并由此推导使用规则:

```toml
# LEAVE IT COMMENTED unless this robot genuinely needs a different value: install.sh
# copies this file to /etc/robot/robotd.toml once and never overwrites it, so an
# uncommented value is frozen on the board forever while releases move on. That is
# exactly how a fleet ended up standing at kP 120 while the release default said 160.
```

这个模式在全仓的密度可量化:deploy/robotd.toml 85%、deploy/updater.toml 78%、`.cargo/config.toml` 88%、mediad/Cargo.toml 59%;scripts/+hooks/ 的 shell 脚本整体注释比例约 36%(不同文件集口径下测得 10484/3768 或 9393/3408,比例稳定在 36%,但reader 给出的绝对行数 9789/3581 未能复现);Rust 侧 `///`/`//!` 共 18440 行对 96944 行代码(约 19%)。事故叙事的标志句式 `which is how` 在全仓命中 76 处,其中 4 处出现在非常规扩展名文件里——`padd/systemd/padd.service:25`、`mediad/webclient/index.html:611,869`、`scripts/robot-rescue:143`(无扩展名可执行脚本),说明这套写法连 systemd unit 文件和前端 JS 都覆盖了。

### 7.3 单一真相源:先说明为何不能消除重复,再用测试兜底

全仓有 4 处 `[workspace.metadata.*]` + 各自的断言测试(`setup_board_pins_the_same_onnx_target` 等),成立前提写在配置里:这些 shell 脚本用 `curl` 独立抓取执行,读不到 `Cargo.toml`,所以必须携带字面量,于是用测试兜住。同一模式扩展到 CI(`COVERAGE_FLOOR: 70` 单点声明,注释"两份数字就是一份数字加一件会忘的事")与 workspace 成员列表(`default-members` 排除 `duckctl` 的理由是"必须手工在两个 `--bins` 调用点保持一致,而那正是这个仓库反复记下的那种失败")。

全仓用"测试读另一个源文件确认两份声明一致"的漂移守卫共 27 处(按 `CARGO_MANIFEST_DIR` 出现次数,分布在 6 个文件:`xtask/src/main.rs`(20)、`updater/src/config.rs`(3)、`updater/src/spawn.rs`(1)、`xtask/tests/artifact.rs`(1)、`xtask/tests/rescue.rs`(1)、`xtask/tests/sideload.rs`(1))。这个数字是**下界**:它还漏掉了 `include_str!` 型守卫(如 `config.rs:494` 的 `every_unit_on_apply_restarts_is_actually_shipped`),真实的"漂移守卫"总数应更高。

**这套模式有第五个站点,而且是唯一靠构造而非靠断言实现的**:`test-support/src/lib.rs` 的模块头本身就是一份事故记录——"四个测试文件各自长出了一份这个东西的拷贝……改一次 manifest 格式意味着编辑四处,而它们早已在细节上(比如 tar mtime 是否固定)产生了漂移"。它的解法不是"再加一个断言测试",而是让四份拷贝合并成一份共享 crate,且这个 crate 使用与被测引擎验证时相同的 `minisign`/`tar`/`zstd`/`sha2` crate——所以一个 fixture 不可能产出一个"真实代码会以捏造理由拒绝"的 artifact。这比字符串比对更强一档:**消除重复优先于断言重复**,断言测试只是退路。

`robotd-params` crate 的存在理由是一个**结构性**漂移守卫,又强一档:它不是模块而是独立 crate,唯一理由是 `robotctl configure` 要交互式编辑这个文件,"对着一份拷贝的 schema 编辑,就是拷贝的 schema 如何漂移的方式"。其 `registry` 是每个配置键的机器可读索引,完整性由一个**遍历 `Params` 自身序列化**的测试强制——新增配置段落在结构上就不可能忘记同步编辑器,这不是"比对两份文本",而是"比对类型与它自己的镜像"。

**仓库自我批判并升级了这套模式的弱点。** `xtask/tests/artifact.rs` 头部写明:断言两份源文件一致"是较弱的形式:它们描述打包而不观察打包,所以只要描述自洽就通过——包括描述本身是错的时候"。两个真实 bug 同一天先后漏到板子上(一个发布携带了它自己 artifact 不包含的 unit,另一个是 unit 试图 exec 一个 artifact 不包含的二进制,且发生在"为阻止前一个 bug 复现"的测试加上之后两个 commit),促使该文件改为真正打包出 tarball 再打开检查,并列出 4 类只有这样才能捕获的缺陷(没有 unit exec 的二进制如 `robotctl`、hook 的可执行位、生成式 preinstall 模板、`package` 本身是否能跑),每一条都通过"故意破坏它观察旧测试仍然绿"验证过。

### 7.4 docs/design 的 ADR 形态:分级权威规则与机制归属表

docs/design/ 是"设计文档"与"决策记录"的混合体,但关键不是 ADR:ADR 一旦写下即冻结,而这些页面被原地修订并保留修订痕迹。10 篇 design 文档里只有 7 篇有 `Status: draft · Date: … · Owner: pierre` 式头部,另外 3 篇(`docs/design/boot-recovery-net.md`、`docs/design/remote-webrtc.md`、`docs/design/restart-order.md`)完全没有元数据头,改用直接声明"这一页拥有什么机制"的开场句。`docs/project/install-path-gap.md` 标 `Status: closed · Date: 2026-08-05, revised 2026-08-07 and 2026-08-11`,正文用"**Revision note**""**Second revision note**"逐条列出哪些旧论断现在为假,并刻意保留过去时:"kept in the past tense it has earned rather than rewritten as reference — what it is useful for now is the shape of the mistake, not the state of the tree。"

**机制归属表**是真正的治理创新(`docs/README.md`):一个事实只由一页拥有,其他页只写一句话并链接。理由是已发生的事故——"A fact written down in six places drifts in six directions, each of them locally reasonable — which is how six documents came to promise that `updaterd` and `btd` kept their old binaries until the next reboot, two releases after they stopped doing so, including the two pages someone reads while diagnosing exactly that。"

**权威关系分三级、逐页声明,而非一条统一规则**:(1)行为 vs 设计文档 → 文档是 bug(`docs/README.md:24-25`);(2)散落的叙事注释 vs 拥有该机制的页面 → 注释是 bug(`docs/design/restart-order.md:8`);(3)文档 vs 文档 → 非所有者那一份是 bug(`docs/README.md:32-33`)。而 `docs/design/webrtc-console.md:15` 明确反向声明"Where the code and this page could drift, the code is the answer",因为它是在写第一行代码之前写的——同一套治理体系里允许"代码是答案"作为显式声明的例外,而不是默认假设。

代码反向引用文档章节号 112 处(`grep -rn 'design.md §' --include='*.rs'`),抽查的符号名(`NEVER_RESTART`、`RESTART_AFTER_REPLYING`、`reconcile::stale_units`、`restarts_owed`)全部真实存在——说明这套文档确实与代码同步,而非装饰性的"我们也有文档"。

### 7.5 团队反复踩的坑与测试文化

按 261 条实质 subject 关键词归类,唯一可精确复现的最大一类是"一个诊断/消息/文档说了不实的话"——23 条(said/says/claimed/reported/showed/told/denied/described/promised),典型样本:"The transcript said 'healthy' about a robot its own journal called degraded""A reset said it had reset seven slots when it had reset one"。其余子分类(列表漂移、本该是配置却需要发版、无用功、没测试)量级都在个位数,不构成可靠的次级排序,故不在此细分。

测试规模:全仓 1265 个 `#[test]`/`#[tokio::test]` 标注。测试密度与"该组件出错的代价"更相关而非与代码量相关,但最高的是 `xtask`(17.2‰,54/3139)而非 `updater`(16.6‰,363/21845,含 `tests/` 目录后对齐),两者差距在噪声内,不宜断言 `updater` "明显最高"。`#[ignore]` 在这里不是被停掉的测试,而是一种体裁标记——全仓仅 6 处,5 处写明理("perf probe, run manually with --release --nocapture"、"prints the pad block for a human to read"),唯一裸 `#[ignore]`(`robotctl/src/main.rs:4753`)未写理由,是全仓唯一的例外。给人看的探针留在测试套件里而不是删掉,同时不污染 CI——反证了这个仓库没有用 `#[ignore]` 藏坏测试。

### 7.6 CI 的时间预算被当作显式设计约束

`ci.yml` 判断一个新测试是否该加的标准是"它给最慢的 job 增加多少等待",由此推出:默认 `cargo test` 只收进程内测试、需要解包 artifact 或驱动服务的按需运行、不轻易新增 CI job。覆盖率 job 删掉了对 base 分支的第二次插桩运行,把耗时从 7 分钟压到约 2 分钟,代价被明确写下:"a pull request that lowers coverage while staying over the floor no longer says so"。`paths-ignore` 用于 `docs/**` 时,注释同时论证了**过滤方向**的选择——用忽略列表而非包含列表,因为一个新增的顶层目录如果被漏掉,"skip everything" 是错误的失败方向;并记录了工具限制——GitHub Actions 不支持 YAML 锚点,两处列表必须手工保持一致(`&docs`/`*docs` 语法不可用)。这个过滤同时藏着一个已验证的陷阱:被跳过的 job **不报告任何状态**,如果 `main` 开启了必需状态检查,docs PR 会永久 pending——这里之所以安全是因为 `main` 没有必需状态检查(branch-protection API 在这套方案上返回 403)。

## 8. 对 FrontierLab 的价值

**可迁移的工程模式(按依赖项目规模由弱到强排序):**

1. **漂移守卫测试的推理顺序**——先在配置/代码注释里说明"为什么这份重复不能被消除"(如脚本用 `curl` 独立抓取、读不到 `Cargo.toml`),再用测试断言两份声明一致。这几乎不依赖项目规模,任何有 shell 脚本与配置双写的项目都适用,包括 FrontierLab 自己的 `scripts/` + `indices/` 双写场景(如果存在同类重复,值得用同一套推理去审视)。
2. **消除重复优先于断言重复**——`test-support` 的模式(合并四份 fixture 拷贝成一个共享 crate,用真实验证代码同款的库构造 fixture)比"写测试断言两份文本一致"强一档，对任何"多处测试各自手搓 mock 数据"的项目都适用。
3. **故障注入编译进生产二进制而非 `#[cfg(test)]`**——把"某条路径只在系统已经出错时才运行"识别为高风险特征(回滚、降级、fallback 逻辑普遍符合),为其保留一个可在真实环境里显式触发的 fault 接口。这对 FrontierLab 如果涉及具身智能的 sim2real 部署链路(策略加载失败降级、传感器缺失降级)是可直接复用的思路。
4. **外部运行时版本 pin + 断言测试**(ONNX Runtime、NPU runtime、GStreamer 插件三处 `[workspace.metadata.*]` 模式)——任何依赖多个 dlopen 的厂商 runtime/加速库的具身智能项目都会遇到同一类问题("两份版本声明漂移"),这里给出的解法(单一 source of truth + 独立脚本携带字面量 + 测试断言agree)是一个现成模板。
5. **三级文档权威规则 + 机制归属表**——需要文档已经多到会互相矛盾(这里是 10 篇 design + 8 篇 project)才有意义,对 FrontierLab 现有的 `indices/` + `comparisons/` + `papers/` 多层文档结构有一定参考价值,但收益出现的门槛更高,不建议现在就照搬。
6. **陈述句 commit subject**——与 changelog 自动化直接冲突,对需要自动生成发布说明的项目是净负担,可迁移性最弱,不建议作为通用建议。

**与仓库已有方向的关联点:** FrontierLab 现有 `comparisons/world-models/robot-world-action-models.md` 关注机器人世界模型/动作模型,Microduck 的 sim2real 部署链路(MuJoCo+PPO 训练 → ONNX 导出 → 板载 61 维 observation 严格对齐)是一个"训练侧到部署侧契约如何被显式治理"的具体样本,可作为该对比文档里"部署可靠性"维度的一个参照案例——尤其是 §4 提到的 observation 编码三个隐蔽坑,和 §3 的 50Hz 控制环时序预算,都是通用具身智能部署文档里常被略过的细节。

**值得跟进的问题:** (a)姊妹仓库 `microduck_rl` 的训练侧工程规范是否延续同一套"把事故写进配置"的做法,尤其是超参配置里如何体现,本次未覆盖;(b)16-state 行为栈(`docs/ideas/autonomous_behavior.md`)描述的从原型移植的自主行为机制,如果 FrontierLab 关注具身智能的"行为选择/情绪模型"方向,这份文档本身是一个未决问题清单,值得单独跟踪其后续设计文档落地情况。

## 9. 未解问题与后续

**本次分析中被降级或丢弃的 claim(供追溯):**

- **被丢弃(refuted,不应再被引用)**:"`robotd/src/main.rs` 生产代码 0 处 unwrap/expect"——实测为 6 处(均带解释性 `.expect()` message);"27 处漂移守卫分布在 7 个文件,含 `updater/src/policy.rs`"——`policy.rs` 中 `CARGO_MANIFEST_DIR` 出现 0 次,实际是 6 个文件。
- **被数值修正(corrected)**:非 merge 提交数(261,非 250)、命令式提交占比(≈10%,非 1.6%)、commit body 平均长度(215.6 词,非 219)、shell 注释绝对行数(比例 36% 可复现,但 9789/3581 绝对值不可复现)、`which is how` 命中数(76 处含非常规扩展名,非 72/51)、design/ 文档 ADR 头部占比(7/10,非 8/10)、27 处漂移守卫的文件分布(6 个文件,非 7 个)、坑分布次级分类(仅"诊断说谎"23 条可靠,其余降级为"个位数量级、不可精确计数")、测试密度最高的 crate(`xtask` 17.2‰,非 `updater`)、核心作者人数(2 人 4 个 email 组合,非 4 人)、Cargo.toml 注释行数(58 行,非约 55)、mediad/Cargo.toml axum 注释行数(8 行分两段,非 5 行)。
- **本环境限制导致未能验证**:无 Rust 工具链(`cargo`/`rustc` 均 exit 127),`CONTRIBUTING.md` 声称的"macOS 942 tests passing,无排除项"无法实跑验证;生产代码 unwrap/expect 精确数量(以首个 `#[cfg(test)]` 为分界的 awk 统计得 408,但集成测试文件未打 `cfg(test)` 标记会被误计入生产代码,真实数字应更低,置信度标注为 low)。
- **无法核实的推断**:commit subject 风格"靠 review 传承"缺少直接证据(无 PR review 评论访问权限),唯一间接支持是外部贡献者 nityam 的 4 条提交风格吻合;外部贡献者的 commit body 是否豁免"长正文"这条不成文规范,现有数据不足以区分。
- **仓库自身的一处治理裂缝(missed,已补入报告外的观察)**:`docs/ideas/autonomous_behavior.md:8` 把"parity audit"的权威来源指向一个不可公开访问、不会被归档的 `claude.ai` 聊天产物链接,这与该仓库自己"一个事实只由一页拥有、非所有者是 bug"的文档治理规则相悖——是全仓唯一一处把所有权交给仓库外不可复现工件的地方。
- **本次未覆盖**:姊妹仓库 `microduck_rl`(MuJoCo+PPO 训练侧)的工程规范是否延续同一套做法;这套方法论的时间成本(写事故叙事的开销相对收益)没有仓库内数据支撑,4 人核心团队的规模能否放大到更大团队是开放问题。
