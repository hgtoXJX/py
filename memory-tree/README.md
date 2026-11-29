# 圣诞回忆树 · 运行说明

桌面上的 `Index.html` 只是一个页面文件，缺了它依赖的 `vendor/`（Three.js、MediaPipe 模型）和照片，所以**双击打不开**。
这个文件夹把运行条件补齐了：双击 `start.cmd` 就能跑。

![预览](preview.png)

## 快速开始

```
双击  start.cmd
```

脚本会自动找到 Python（没有则用 Node.js）启动本地服务器，并打开 <http://localhost:8000>。

> 必须通过 `http://localhost` 访问，不能直接双击 `index.html`：页面用了 ES Module 和 `fetch`，`file://` 协议会被浏览器拦截。

## 加自己的照片

- 把照片放进 `images/`，命名随意，按文件名数字顺序加载（`1.jpg`、`2.jpg`…，最多扫描 120 张，支持 jpg / jpeg / png / webp）。
- 或者直接在页面里点 **「选择照片」/「选择文件夹」**（只在本次会话生效，不写入磁盘）。
- `images/` 里现在是 6 张自动生成的占位图，换成自己的即可。
- 建议单张不超过 1600px 宽，横图竖图都行，照片会自动贴到树的枝头上。

## 手机使用

手机和电脑连**同一个 WiFi**，然后：

1. 电脑上双击 **`start-https.cmd`**（证书已经生成好了；如果删了证书，先右键运行 `make-cert.ps1`）。
2. 窗口里会打印地址，形如 `https://10.160.159.127:8443/`，**以窗口打印的为准**。
3. 手机上打开 **`手机扫码.png`** 扫码，或手动输入地址。
4. 浏览器提示"连接不是私密连接 / 证书不受信任" → **高级 → 继续访问**。
5. 点页面左上角 **「开启手势」**，允许摄像头。

> 电脑端是 8000 端口（`start.cmd`），手机端 HTTPS 是 8443 端口（`start-https.cmd`）。
> 二维码是按当前局域网 IP 生成的，换 WiFi / IP 变了之后要重新生成（启动窗口会打印新地址）。

### 只看不用手势

`start.cmd` 起 HTTP 后，手机访问 `http://<电脑IP>:8000/` 也能看、能点按钮，但摄像头会被浏览器禁用——因为 http 不是"安全上下文"，只有 https 或 localhost 才能开摄像头。

打开页面后点 **「摄像头」** 授权，然后：

| 手势 | 效果 |
| --- | --- |
| 握拳 | 收拢成树形 |
| 张开手掌 | 散开 |
| 捏合 | 聚焦某张照片 |

手势不可用时，右上角的「树形 / 散开 / 聚焦」按钮一样能切换。

### 手势不识别？按顺序排查

1. **地址必须是 `https://`**。用 `http://` 打开时浏览器直接禁用摄像头（页面会弹窗提示）。
2. **别用微信 / QQ 内置浏览器**，用系统浏览器（Safari / Chrome / Edge）打开链接。
3. **权限弹窗要选"允许"**；Android Chrome 可以点地址栏的锁图标 → 摄像头 → 允许，然后刷新。
4. **看左上角状态文字**：
   - `手机需用 HTTPS 打开才能启用摄像头` → 换 https 地址
   - `摄像头不可用：没有摄像头权限` → 去系统设置里给浏览器开摄像头权限
   - `正在加载手势模型…` → 首次要下载约 17 MB（局域网很快），等几秒
   - `举起手：握拳=树形 · 捏合=聚焦 · 张开=散开` → 模型已就绪，是姿势/光线问题
5. **IP 变了要重新生成证书**：换 WiFi 后先 `.\make-cert.ps1`，再重启 `start-https.cmd`，否则浏览器会一直报证书错误（虽然点"继续"也能用）。
6. **打开调试面板**：地址后面加 `?debug=1`，例如
   `https://10.109.204.15:8443/?debug=1`
   左下角会显示：
   ```
   secureContext : true
   camera        : ready
   video         : 640x480  readyState=4  playing
   model         : ready (CPU)        ← 手机端默认 CPU，说明模型正常
   frames/detect : 900 / 450  hands=12  ← hands 是检测到手次数
   gesture       : open  ext=1.9  pinch=0.6
   last error    : -
   ```
   - `model` 一直 `loading…` 或 `error: …` → 把 `last error` 那行发我
   - `hands` 一直是 0 → 手没进画面 / 太暗 / 太远；如果 `model` 显示 `ready (GPU)`，请先用 CPU 模式试：地址后加 `?cpu=1`（手机现在默认就是 CPU）
   - 手机端默认用 CPU 推理（更稳）；桌面端优先 GPU，GPU 5 秒检测不到手会自动切 CPU
7. **姿势要点**：手掌正对镜头，距离 40–70 cm，整只手都在画面里，光线从正面照；握拳要握实，张开要把五指分开，捏合是拇指和食指指尖相碰。

## 聚焦照片看不清？（已优化）

之前的聚焦模式里照片会发白、过曝，原因是：曝光倍数 2.1、泛光阈值 0.65（照片亮部也会泛光）、相框金属度 1.0 反光过强。现在做了这些调整：

- **泛光收敛**：进入聚焦时 bloom 强度平滑降到原来的 8%，阈值提到 1.02（照片本身不再发光，只保留星星的辉光）
- **曝光联动**：聚焦时整体曝光降到 0.45 倍，背景自然变暗
- **暗角遮罩**：新增一层径向遮罩，聚焦时四周压暗，视线集中在照片上
- **相框降反光**：金属度 1.0 → 0.9、粗糙度 0.15 → 0.3，边框不再亮成白条
- **照片色彩**：改回受色调映射，和右下角缩略图颜色一致，不再偏亮偏灰
- **尺寸**：手机端聚焦放大 3.3 倍、桌面 4.4 倍，手机上不会被底部面板挡住太多

调试用参数：`?focus=1` 直接进入聚焦第一张；`?focus=1&sim=240` 供无头截图使用。
## 手机和电脑不在同一网络（用流量也能打开）

用 Cloudflare 免费临时隧道（`tools/cloudflared.exe`，已内置）：

1. 电脑上**双击 `start-tunnel.cmd`**
2. 等 5–15 秒，窗口里会出现：

   ```
   ==================================================================
     公网地址（手机用流量 / 别的 WiFi 都能打开）
     https://xxxx-xxxx-xxxx.trycloudflare.com
   ==================================================================
   ```

3. 手机扫 `公网扫码.png`（每次启动自动重新生成），或手动输入这个地址
4. 直接用，不用装证书——这是 Cloudflare 的正规 HTTPS 证书，摄像头、手势都能正常用

注意事项：

- **链接是公开的**：知道地址的人都能看到页面和照片，别随手发到群里；
- **电脑要一直开着**，`start-tunnel.cmd` 的窗口也**不能关**，关掉就断开；
- **地址每次启动都会变**，用窗口里当次打印的；
- 走的是 Cloudflare 中转，照片多、画质高时首次加载会慢一点。

### 其他方案对比

| 方案 | 优点 | 缺点 |
| --- | --- | --- |
| Cloudflare 隧道（推荐） | 免费、免公网 IP、自带 HTTPS、不用装 App | 链接公开、依赖电脑开机、地址会变 |
| Tailscale / ZeroTier | 私有网络，只有自己的设备能访问 | 手机要装 App 并登录；HTTPS 配置麻烦，摄像头可能受限 |
| 部署到 Vercel / Netlify / GitHub Pages | 电脑不用开，随时能访问 | 照片会被一起公开；需要把 vendor 和 images 都上传（约 48MB） |
| 公网 IP + 端口映射 | 直连、速度快 | 家宽基本没有公网 IPv4，且要在路由器上配置 |
## 公网访问时手势模型加载慢 / 加载失败（已优化）

手机上模型要下 wasm（9.4MB）+ 模型（7.8MB），走公网隧道时上行带宽有限，原来看起来像"卡住/失败"。现在做了四层优化：

1. **gzip 传输**：服务端对 `vendor/` 下的 js / wasm / task 实时压缩（首次请求压缩后缓存在内存）

   | 文件 | 原始 | gzip 后 |
   | --- | --- | --- |
   | vision_wasm_internal.wasm | 9.42 MB | **2.90 MB** |
   | hand_landmarker.task | 7.82 MB | **5.88 MB** |
   | three.module.js | 1.27 MB | 0.26 MB |
   | index.html | 68 KB | 21 KB |

   模型相关从 **17.2 MB → 8.8 MB**。

2. **长缓存**：`/vendor/` 和 `/images/` 返回 `Cache-Control: public, max-age=31536000, immutable`。
   手机第二次打开直接读本地缓存，**不再重复下载**。

3. **手机端按需加载**：进入页面时不再预下载模型，点「开启手势」才开始加载；
   页面本身（几十 KB）可以秒开。

4. **失败自动重试**：模型加载失败会每 2.5 秒自动重试，最多 2 次；状态栏会显示
   `正在加载手势模型… 12s` 这样的计时，方便判断是不是还在下载。

> 实测（通过 trycloudflare 隧道）：`task` 5.88 MB、`wasm` 2.90 MB、首页 20.7 KB，均带
> `Content-Encoding: gzip` 且命中 `immutable` 缓存头。
>
> 首次加载请保持网络，8.8 MB 在 4G 下约 10–30 秒；加载完一次之后再打开基本是瞬间的。

5. **先下载、再初始化**（解决"初始化超时"）：之前是让 MediaPipe 边下模型边初始化，
   慢网下 12–20 秒超时先到，模型却没下完，于是报 `GPU 初始化超时` 并不断重试。
   现在的顺序是：
   - 页面自己用 `fetch` 把模型下完，状态栏显示 `正在下载手势模型 3.2MB`（有进度就不会以为卡死）
   - 下完**存进内存生成 blob 地址**，再把这个 blob 地址交给 `createFromOptions`，
     MediaPipe 不会再走一次网络（这是之前"初始化超时"的真正原因：它自己又下了一遍 5.9MB）
   - 重试时直接复用内存里的模型，不会从头再下
   - 初始化超时放宽到 **CPU 60 秒 / GPU 30 秒**
   - 失败会自动重试 2 次；错误信息会带上具体是哪个 delegate 失败（如 `CPU: ... | GPU: ...`），
     调试面板 `model` 一行可以直接看到，`model timing` 一行显示"下载耗时 + 初始化耗时"

## 目录结构

```
圣诞回忆树/
├─ index.html                 页面本体（桌面 Index.html 的副本，文案在里改）
├─ start.cmd                  一键启动
├─ server.py                  Python 本地服务器（静态文件 + /api/photos + 可选 HTTPS）
├─ server.js                  Node 版本，等价（没装 Python 时用）
├─ make-cert.ps1              生成 cert.pem / key.pem
├─ images/                    照片（1.jpg、2.jpg…）
└─ vendor/
   ├─ three/
   │  ├─ three.module.js      three.js 0.160.0
   │  └─ addons/              EffectComposer / UnrealBloomPass / RoomEnvironment 等
   ├─ mediapipe/
   │  ├─ vision_bundle.mjs    @mediapipe/tasks-vision 0.10.14
   │  └─ wasm/                手势识别 WASM（SIMD + 非 SIMD 两套）
   └─ models/
      └─ hand_landmarker.task 手势模型（7.5 MB）
```

页面里的 `importmap` 把 `three` 指向 `./vendor/three/three.module.js`，`three/addons/` 指向 `./vendor/three/addons/`，MediaPipe 走 `./vendor/mediapipe/`——和这个目录结构是一一对应的，不要随意改路径。

## 常见问题

**页面一片黑 / 一直转圈**
按 F12 看 Console。最常见的是从 `file://` 直接打开，或者资源 404。确认地址栏是 `http://localhost:8000/`。

**端口被占用**
`start.cmd --port 8080`，然后访问 <http://localhost:8080>。

**手机打不开**
1. 手机和电脑要连同一个 WiFi（别用热点/校园网隔离）；
2. Windows 防火墙首次会弹窗，勾选"专用网络"允许 Python；
3. 用的是 `--https` 时注意是 `https://` 且端口 `8443`。

**摄像头是灰的**
只有 `https://` 或 `localhost` 才能调摄像头；用 `http://10.x.x.x:8000` 访问时会被禁用，属正常。

**没有 openssl**
`make-cert.ps1` 会去找 Git 自带的 openssl（`D:\git\Git\usr\bin\openssl.exe`）。没有 Git 的话，先装 Git for Windows，或改用 ngrok / cloudflared 提供 HTTPS。

**想改文案 / 主题**
全部在 `index.html` 里搜中文：`<title>`、`#brand h1`、副标题，以及 `CONFIG` 里的粒子数量、颜色。

## 版本

| 依赖 | 版本 | 说明 |
| --- | --- | --- |
| three.js | 0.160.0 | 本地 `vendor/three` |
| @mediapipe/tasks-vision | 0.10.14 | 本地 `vendor/mediapipe` |
| hand_landmarker.task | float16 / 1 | 已校验（与官方 model 的 git blob 一致） |

全部依赖已本地化，运行时不联网。

## 从 Git 仓库克隆后

仓库版本为了控制体积，做了三处删减，用之前注意：

| 缺少的东西 | 怎么补 |
| --- | --- |
| `tools/cloudflared.exe`（53 MB 二进制） | 运行 `powershell -ExecutionPolicy Bypass -File tools\get-cloudflared.ps1` 自动下载 |
| `cert.pem` / `key.pem`（已列入 .gitignore） | 运行 `.\make-cert.ps1` 重新生成 |
| `vendor/three/addons/libs/`（未用到的三方库） | 不需要，页面只用到 postprocessing 和 environments |

另外，如果把它部署到 **GitHub Pages**（纯静态）：

- 没有 `server.py`，`/api/photos` 会 404，页面会自动回退到扫描 `images/1.jpg…`，照片照常显示；
- 没有 gzip，模型会以 17 MB 原样传输，首次加载比本地服务器慢，建议在 WiFi 下加载一次；
- 摄像头需要 HTTPS，Pages 自带证书，可以直接用。