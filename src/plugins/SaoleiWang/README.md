# SaoleiWang - 扫雷网录像上传插件

链接 [扫雷网（saolei.wang）](https://saolei.wang) 账户；标准模式公平胜局**新收集
BV / 新 PB / 破纪录（3BV/s、STNB）**时，自动把本局 evf 录像原样上传，结果弹窗
回显（上传行为可在插件设置中改为逐次询问）；可选开启**旁观**：每局结束后
自动上传录像供粉丝在线观看（看后销毁不保存）。

## 使用

1. 在插件管理器中打开「SaoleiWang」标签页，点击 **连接扫雷网账号**。
   - 走**设备授权流**（无需复制粘贴令牌，插件不经手密码）：插件向雷网
     发起授权请求并打开系统浏览器跳到授权页，用户在**雷网自己的页面**
     点「允许」，插件自动轮询拿到 90 天有效期的 Bearer token；
   - 令牌与用户 ID 存放在插件数据目录
     `data/plugin_data/SaoleiWangPlugin/credentials.json`，请勿外传
     （等同于 90 天登录态）。
2. 正常游戏。当一局满足以下全部条件时，插件先调雷网**纪录预检**
   `/api/public/v1/record_check`（级别 / BV / 用时，JSON 不传文件），
   以**雷网库**为准判定本局算不算纪录，再按本地开关决定是否上传：
   - 标准模式（mode=0）——无猜等模式雷网暂不收录，不触发；
   - `is_official` 且 `is_fair`（正式、公平：局中没有用空格看概率等辅助）；
   - 初级 / 中级 / 高级（自定义难度不触发）；
   - 胜局。
3. **上传设置**：插件面板内「上传设置」区可直接切换（即时生效并保存），
   也可在「插件列表右键 → 设置…」对话框中调整：
   - 自动上传新BV录像（默认开）：首次完成某 BV（雷网判定 firstBv）直接上传；
   - 自动上传新PB录像（默认开）：创本 BV 个人最好成绩（雷网判定 pbBv）
     直接上传；同 BV 桶内 Time / 3BV/s / STNB 三维度单调等价，破 PB 即
     三维度全破，与下一开关任一开即上传；
   - 自动上传纪录录像（默认开）：破本 BV 纪录（Time / 3BV/s / STNB，
     与「新PB」开关任一开即上传）；
   - 非纪录录像弹窗确认是否上传（默认关）：普通胜局也询问；
   - 上传成功后打开录像页（默认关）：取上传响应的 videoId 直开 `/video/<ID>` 详情页；响应无 ID 时回落站点首页。
   纪录局对应开关关闭时静默跳过（不弹窗打断）；预检失败（网络不通）时
   静默跳过本次上传。
4. 录像（`GameFinishedEvent.raw_data`，evf4）在后台线程原样上传到
   `/api/public/v1/upload`（multipart，Bearer token 鉴权）。
   站点会做完整校验（大小 ≤500KB、md5 去重、模式、完成度、软件版本、
   签名注册等），失败原因会原样弹出；成功后透传雷网侧 firstBv/pbBv 判定。

## 旁观设置（默认关闭）

面板「旁观设置」区一个开关，与上面的成绩上传**完全独立**（练习语义）：

- **允许旁观**（默认关）：每局终局（完成 win 或踩雷 fail）后自动把完整
  evf 原样 `POST /api/watch/upload?gameId=<局终微秒时间戳>`
  （octet-stream，Bearer token）。雷网侧重放校验后**暂存围观**：
  在线练习列表 / 旁观 feed 复用网页在线练习同一套机制，粉丝可实时观看；
  **看后销毁不保存**——不入 `video` 表、不参与排行，24 小时轮转、
  每人 ≤20 条；完整局计练习完成值（plays/wins，胜局另计活跃值
  初级 1 / 中级 4 / 高级 10，同 gameId 重试只计一次）；5 分钟没收到
  新录像自动从练习列表退场。
  上传全程静默（不打断游戏），失败只记插件日志。

## 本地数据

| 文件 | 内容 |
|------|------|
| `credentials.json` | Bearer token、uid、用户名、过期时间（90 天，过期后重新点连接） |

（旧版 `records.json` 本地纪录已于 2026-12-13 退役：纪录判定以雷网库为
准，换电脑 / 网页上传不再导致本地基线漂移误报。历史文件留在数据目录
无害，可自行删除。）

## 合作方 key（X-Api-Key）

公开端点要求合作方 key：插件发起连接与上传时自动携带。key 在雷网
管理后台创建（明文仅创建时回显一次），**不进仓库**（`api_key.txt`
已 gitignore），按以下优先级读取：

1. 环境变量 `SAOLEIWANG_API_KEY`；
2. 插件包目录 `src/plugins/SaoleiWang/api_key.txt`（打包分发时注入）；
3. 插件数据目录 `data/plugin_data/SaoleiWangPlugin/api_key.txt`
   （用户自行放置，单行文本）。

「来自元扫雷」来源标记走双通道：upload 的 from_site 直接取 key 的
`api_key.id`；授权签发时也会把 app 名写入 `user_token.partner`
（审计与兜底）。

## 设备授权流协议（与雷网 `connect_session` 表对应）

```
插件                                    雷网
 │ POST /api/public/v1/connect/start ──→ 生成高熵 code（只存 sha256）
 │ ←── {code, authorize_url, expires_in, interval}
 │ webbrowser.open(authorize_url)
 │        用户浏览器登录态点「允许」 ────→ status 0→1 + 写 uid
 │ GET /api/public/v1/connect/poll ─────→（每 interval 秒）
 │ ←── {status: pending} …
 │ ←── {status: authorized, token, uid, username, expires_in}
 │（token 明文仅此一次；服务端原子标记已消费，重放得 consumed）
```

注意：纪录判定完全基于**雷网库**（上传前预检）。弹窗展示的「原纪录」
取自服务端返回的该 BV 现最快成绩。

## 已知限制

- 授权 90 天过期（`/connect` 页签发口径；过期重新点连接即可）；
- 上传走雷网统一限流：普通用户每 7 天 100 盘、低信任账号 24 小时 5 盘、
  合作方接口按 key 限速（`api_key.rate_per_min`）；
- 同一录像（md5 相同）重复上传会被拒；
- evf 内的「玩家标识」在站点首次上传时会注册为该账号的录像签名，建议把
  元扫雷的玩家标识设为雷网用户名，避免标识被他人先注册导致 403。
