# 原型多视口自动检查与 `@2x` PRD 表内高清切图手册

极简 PRD 的 `需求说明` 表第 3 列（宽 `290px`，点击可放大高清预览）对配图有明确要求：**清晰 `@2x` 视网膜分辨率、裁切紧凑无大片空白背景、绝不把画布外置调试面板截进图里**。

---

## 一、双视口零溢出与零报错自动巡检（Playwright / Headless）

在交付原型或导出切图前，对每个核心状态运行以下双视口断言（可绑定进 `bench.json` 的 `check_command`）：

```javascript
// verify_prototype_viewports.mjs
import { chromium } from 'playwright';

const URL = process.env.PROTO_URL || 'http://127.0.0.1:8765/index.html';
const VIEWPORTS = [
  { name: 'standard', width: 393, height: 835 },
  { name: 'compact', width: 320, height: 667 },
];
const STATES = (process.env.PROTO_STATES || 'default,single,empty,receipt').split(',');

const browser = await chromium.launch();
const errors = [];

for (const vp of VIEWPORTS) {
  const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  page.on('pageerror', (err) => errors.push(`[${vp.name}] pageerror: ${err.message}`));
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(`[${vp.name}] console.error: ${msg.text()}`);
  });

  for (const st of STATES) {
    await page.goto(`${URL}?state=${encodeURIComponent(st)}`, { waitUntil: 'networkidle' });
    const overflow = await page.evaluate(() => {
      const el = document.querySelector('[data-app-frame]') || document.documentElement;
      return el.scrollWidth - el.clientWidth;
    });
    if (overflow > 1) {
      errors.push(`[${vp.name} / state=${st}] 横向溢出 ${overflow}px (scrollWidth > clientWidth)`);
    }
  }
  await ctx.close();
}

await browser.close();
if (errors.length) {
  console.error('PROTOTYPE CHECK FAILED:\n' + errors.join('\n'));
  process.exit(1);
}
console.log('PROTOTYPE VIEWPORT & CONSOLE CHECK PASSED');
```

---

## 二、导出嵌入极简 PRD 三列主表的 `@2x` 配图规范

1. **单模块多态拼图（最推荐用于交互卡片，如「默认态 → 编辑态 → 置灰防呆态 → 完成回执态」）**：
   - 用一个干净的浅灰/白底横向画板（仅放 2～4 个紧凑状态卡片 + 底部 12px 简短状态小标签，不放冗长文字说明），以 `deviceScaleFactor: 2` 对容器元素直接 `locator.screenshot({ path: 'imgs/module_1_2x.png' })`。
2. **完整单屏页面切图（用于独立页面，如教程页、连接器三屏）**：
   - 只截取 `[data-phone-screen]` 纯净屏幕节点（隐藏外侧极端状态调试台），确保嵌进飞书 `290px` 列宽时一眼看清版式、点开大图时文字锐利不糊。
3. **目视自检**：
   - 切完图后必须用 `read_file` 打开生成的 `.png` 目视检查一次：确认无字体缺失方块、无滚动条遮挡文字、无任何禁用旧术语，再交给 `prd-spec-writer` 入表。
