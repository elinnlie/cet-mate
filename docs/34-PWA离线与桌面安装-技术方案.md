# PWA：离线兜底与「添加到主屏幕」

## 目标

让 iPad / 手机把 CET Mate 当 App 用：主屏一个图标、点开全屏无地址栏、断网还能看到应用壳，不用上架应用商店、不用开发者账号。

## 涉及文件

| 文件 | 作用 |
| --- | --- |
| `public/manifest.webmanifest` | 应用清单：名称、图标、启动地址、全屏模式、主题色 |
| `public/sw.js` | Service Worker：预缓存壳资源、拦截请求、离线回退 |
| `public/icon-192.png` / `icon-512.png` | 清单图标（橙底白 C，品牌色 `#d97757`） |
| `public/apple-touch-icon.png` | iOS 主屏图标（180×180，iOS 不读 manifest 的 icons） |
| `index.html` | 挂 manifest、apple 系列 meta、theme-color |
| `src/main.tsx` | 生产环境注册 Service Worker |
| `src/vite-env.d.ts` | 引入 `vite/client` 类型，让 `import.meta.env` 通过 tsc |

`public/` 下的文件由 Vite 原样复制到 `dist/` 根目录，不需要额外配置。

## 请求链路

**首次安装**

1. 用户用 Safari / Chrome 打开站点，浏览器读到 `manifest.webmanifest`
2. 主屏出现「添加到主屏幕」，图标取自 apple-touch-icon 或 manifest icons
3. 页面加载完后 `navigator.serviceWorker.register('/sw.js')`
4. SW `install` 阶段把壳资源（`/`、`/index.html`、manifest、图标）写进 Cache Storage
5. `activate` 阶段清掉旧版本缓存并 `clients.claim()` 接管已开的页面

**之后每次访问**

| 请求类型 | 策略 | 原因 |
| --- | --- | --- |
| 页面导航 | 网络优先，失败回退缓存 `index.html` | 保证能拿到新版本，断网也不白屏 |
| `/api/*` | 完全绕过 SW | 数据必须实时，缓存会导致做完题看不到进度 |
| 带 `Range` 的请求（PDF / 音频） | 绕过 SW | 分块请求交给浏览器原生处理 |
| 其他同源静态资源 | 缓存优先，命中即返回 | 文件名带 hash，内容不会变 |
| 跨域请求 | 不拦截 | 不替第三方做缓存决策 |

## 关键设计决策

1. **只有生产环境注册 SW**：`import.meta.env.PROD` 判断。开发时 SW 会缓存住旧的 HTML，HMR 改了看不到效果，调试体验极差。
2. **页面导航用「网络优先」而非缓存优先**：这是 SPA 最容易踩的坑——缓存优先会导致发版后用户一直打开旧页面。静态资源则相反，用缓存优先，因为文件名带内容 hash。
3. **API 一律不缓存**：题库、进度、AI 流式回复都不能缓存。`/api/` 前缀直接 return，让浏览器自己处理。
4. **`Range` 请求不拦截**：PDF 和音频是分块加载，SW 一旦缓存了片段会破坏 `<audio>` 的拖动进度和 PDF 的翻页。
5. **manifest 用 `display: standalone`**：全屏无地址栏。`orientation: any` 是因为项目本身已适配横竖屏。
6. **图标自己生成（PIL 画，不用在线工具）**：橙底白 C，和品牌色一致；iOS 和 Android 对图标形状的处理不同，所以给满幅方图，让系统自己裁圆角。

## 实测结论

- `npm run build` 通过，`dist/` 下 `manifest.webmanifest`、`sw.js`、三个图标齐全
- `vite preview` 起服务后逐个请求：manifest / sw.js / icon-192 / icon-512 / apple-touch-icon 全部 200
- manifest 内容校验：`name=CET Mate`、`display=standalone`、`icons=3`
- 构建产物 `dist/index.html` 里 manifest、apple-touch-icon、theme-color、description 均正确输出
- **未做真机安装验证**：Service Worker 要求 HTTPS 或 localhost，局域网 http 地址下不会注册，必须部署到带证书的站点才能测「添加到主屏幕」

## 常见坑 / 面试可讲的点

- **SW 只在安全上下文生效**：`https://`、`localhost`、`127.0.0.1` 可以，`http://192.168.1.5:5173` 不行。所以「iPad 装到桌面」这件事必须等服务部署好、有 HTTPS 之后才能验证，不能拿局域网地址试。
- **iOS 和 Android 两套图标机制**：Android 读 manifest 的 `icons`，iOS 只认 `<link rel="apple-touch-icon">`。只配 manifest 的话，iPad 上图标会是网页截图。
- **缓存策略必须按资源类型分开**：同一个 SW 里，HTML 要新、静态资源要快、API 要真。全都缓存优先 = 用户永远看不到更新；全都网络优先 = PWA 离线能力等于零。
- **发版后 SW 不会立刻更新**：新 SW 要等所有旧页面关闭才 `activate`。这里用 `skipWaiting()` + `clients.claim()` 让它立即接管，代价是如果新版本有 bug 会直接生效——对小项目是划算的取舍。
