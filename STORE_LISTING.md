# DJI AutoRec — 商店上架文案

> 可直接复制到 Connect IQ Developer Portal 的 beta / 正式 listing。
> Beta 包：`bin/DJI-AutoRec-beta.iq`（beta id `c06540c0-f947-4f96-a248-8ec8c9c7a73a`，上传时勾 "Beta App"）
> 正式包：`bin/DJI-AutoRec.iq`（id `8f3a5c21-6d47-4e9b-b2a8-1c5f0d9e7a31`，不勾 Beta App）

## 一、简短描述（Short description）

**中文**
> 用 Garmin 手表遥控 DJI Osmo Action 相机录像：运动开始自动开录，结束自动停录，全程无需掏出手机。

**English**
> Control DJI Osmo Action recording from your Garmin watch. Auto-start on activity, auto-stop on finish — no phone needed.

## 二、详细描述（Full description）

**中文**

> DJI AutoRec 是一个 Connect IQ 数据字段，通过蓝牙低功耗（BLE）直连 DJI Osmo Action 相机，把录像控制集成进你的运动页面。
>
> 功能：
> • 自动联动：开始骑行/跑步计时即开录，结束并保存即停录
> • 暂停不停止：中途暂停（如等红灯）不会中断录像，不产生碎片文件
> • 实时状态：显示连接状态、机型、REC 指示与录制时长
> • 可靠控制：每条命令等待相机应答，失败自动重发，并以振动提示结果
> • 自动重连：断开后自动重扫重连；相机休眠时发送拍录键唤醒
>
> 使用方法：
> 1. 在运动的「活动设置 → 数据页」中添加本字段
> 2. 相机开机并开启无线连接（手机 Mimo 不要连接）
> 3. 首次使用需在相机屏幕确认配对；之后自动静默重连
> 4. 启动运动计时即自动开录
>
> 兼容：已在 Forerunner 255 + Osmo Action 4 上验证。支持 2022 年后、具备 CIQ BLE central 能力的手表（Fenix 7/8、Epix 2、FR265/955/965、Venu 3/4 等，完整列表见 manifest）。相机协议与 DJI 官方 R SDK 同源，Action 5 Pro / Action 6 / Osmo 360 为理论兼容、尚未逐一实测。
>
> 注意：本版本为 Beta 测试版，用于收集多机型兼容性反馈。

**English**

> DJI AutoRec is a Connect IQ data field that controls DJI Osmo Action cameras over Bluetooth Low Energy, right from your activity screen.
>
> Features:
> • Automatic: recording starts when your activity starts and stops when you finish
> • Pause-safe: pausing your activity (e.g. at a traffic light) does not stop recording or create fragmented clips
> • Live status: connection state, camera model, REC indicator and recording time
> • Reliable: every command waits for an acknowledgement, retries on failure, and confirms with a vibration
> • Auto-reconnect: reconnects after a drop and wakes a sleeping camera
>
> How to use:
> 1. Add the field under Activity Settings → Data Pages
> 2. Power on the camera with wireless enabled (disconnect the Mimo app)
> 3. Confirm pairing on the camera once; subsequent connections are silent
> 4. Start your activity — recording begins automatically
>
> Compatibility: verified on Forerunner 255 + Osmo Action 4. Supports 2022+ watches with CIQ BLE central capability (Fenix 7/8, Epix 2, FR265/955/965, Venu 3/4, etc.; see manifest for the full list). The camera protocol follows DJI's official R SDK; Action 5 Pro / Action 6 / Osmo 360 are expected compatible but not individually tested.
>
> Note: this is a Beta build for gathering multi-camera compatibility feedback.

## 三、隐私政策（要点 + 全文）

**要点**（填问卷/自查用）
- **收集的个人数据**：无。不收集姓名、邮箱、位置、健康或身份信息。
- **网络传输**：无。应用没有任何联网/上传代码。
- **权限**：仅 `BluetoothLowEnergy`，用于发现并控制你自己的相机。
- **本地存储**：仅在手表存一个布尔值 `everPaired`，记录是否曾配对，用于优化重连。不含个人信息，卸载即清除。
- **第三方**：无广告、无分析 SDK、无追踪器。
- **GDPR**：不处理个人数据，因此无相应义务。

**全文（可直接作为隐私政策 URL 的内容）**

> **隐私政策 / Privacy Policy**
>
> DJI AutoRec 不收集、不存储、不传输任何个人数据。
>
> 本应用仅通过蓝牙低功耗（Bluetooth LE）与你自己的 DJI Osmo Action 相机通信，用于发送录像控制命令并接收相机状态。应用不包含任何互联网连接、数据上传、广告或分析代码。
>
> 应用在你手表本地保存一个非个人化的标记（`everPaired`），用于判断是否需要重新确认配对；该数据不会离开你的设备，卸载应用后即被清除。
>
> 应用不使用位置、传感器、通讯录或通讯权限，不访问你的健康数据或活动记录内容（仅读取活动的开始/暂停/结束事件以触发录像命令）。
>
> 联系我们：[你的联系邮箱] · 项目地址：https://github.com/H8361/garmin_connect_dji
>
> *DJI AutoRec does not collect, store, or transmit any personal data. It communicates only with your own DJI Osmo Action camera over Bluetooth LE. No internet access, analytics, advertising, or tracking is used. A single non-personal flag is stored locally on your watch to streamline re-pairing. Contact: [your email].*

## 四、上架问卷填写建议

| 项 | 建议 |
|---|---|
| 分类 | Utilities 或 Sports & Fitness（数据字段归类） |
| 是否收集个人数据 | **No**（这是关键，能省掉大部分 GDPR 表单） |
| 是否使用 Communications 权限 | No |
| 隐私政策 URL | 本仓库根目录的 `PRIVACY.md`（如 `https://raw.githubusercontent.com/H8361/garmin_connect_dji/master/PRIVACY.md`，或发布到 GitHub Pages 的页面） |
| 截图 | 用 `icon/store/screenshot-*.png`（600×600，≤150 KB，按真机代码绘制：录制中红色 `■ Rec 0:15`、已连接 `A4 · connected`、连接中 `A4 · connecting`）|

## 上传前 checklist

- [ ] 联系邮箱占位符替换为真实地址（本文件 `[你的联系邮箱]` 与 `PRIVACY.md` 的 `[your email]`）
- [ ] 确认 beta 包用 beta id 且勾选 "Beta App"，正式包用正式 id 不勾
- [ ] 确认上传账号与 `developer_key.der` 匹配
- [ ] 商店主图 `icon/store/app-icon-500.png`、设备图 `icon/store/device-icon-128.png`、Hero 图 `icon/store/hero-1440x720.png` 已上传
- [ ] 详情页截图 `icon/store/screenshot-*.png` 已上传（按代码绘制的 3 张；如有可能再补真机拍屏）
