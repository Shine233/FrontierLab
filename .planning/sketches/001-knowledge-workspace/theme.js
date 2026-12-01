(() => {
  const key = 'frontierlab-preview-theme';
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  let preference = 'system';
  try {
    const saved = localStorage.getItem(key);
    if (['system', 'light', 'dark'].includes(saved)) preference = saved;
  } catch {}

  function apply() {
    document.documentElement.dataset.theme = preference === 'system'
      ? (system.matches ? 'dark' : 'light') : preference;
  }
  apply();
  system.addEventListener('change', apply);
  document.addEventListener('DOMContentLoaded', () => {
    const control = document.getElementById('theme-select');
    control.value = preference;
    control.addEventListener('change', () => {
      preference = control.value;
      apply();
      try {
        localStorage.setItem(key, preference);
      } catch {
        control.title = '浏览器存储不可用；本次选择仍生效，刷新后恢复跟随系统。';
      }
    });
  });
})();
