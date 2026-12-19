**简体中文** | [English](DESIGN.md)

# Garmin 手表联动控制 DJI Osmo Action 系列录像 — 详细设计

> 目标：手表上开始运动 → Action 相机自动开始录像；手表上结束运动 → 相机自动停止录像。
> 全程只操作手表，不碰相机、不掏手机。
> 日期：2026-10-26（编码实现后已更新协议章节；2026-12-19 增补多机型与 UI 更新）
>
> **实现状态**：代码已按本方案完成（`datafield/` 数据字段工程 + `testapp/` 调试 App +
> `shared/` 协议与客户端），并已在 Connect IQ 9.3.0 下对全部 39 个目标机型**编译通过**
> （产物在 `bin/`）。协议随后续调研升级为 **DJI 官方 R SDK 协议**（比最初调研到的
> Mimo 逆向协议更权威），详见第 4.2/4.3 节。已在 FR255 + Action 4 上端到端验证；
> 多机型识别（Action 4 / 5 Pro / 6 / Osmo 360）与单行状态 UI 已实现，真机仅验证过 Action 4 + FR255。

---

## 1. 结论与推荐路线

**可行，推荐"手表直连相机"方案：在手表上开发一个 Connect IQ（CIQ）数据字段（Data Field），通过 BLE（central 角色）直连 Action 4，发送 DJI 官方 R SDK 协议命令来开始/停止录像。不需要手机参与，不需要改装相机。**

这条路线的三个可行性支柱（均已验证存在）：

1. **Garmin 官方已为 GoPro 做过一模一样的事**：Connect IQ Store 里的官方 App「GoPro® Camera Control」（2024 年 8 月上线，Garmin 自研），就是手表通过 BLE 控制运动相机开始/停止录像。证明"手表 BLE central ↔ 运动相机"这条链路是产品级的。Garmin 只做了 GoPro，没做 DJI——所以需要自己写。
2. **DJI 相机的 BLE 控制协议已被逆向并开源**：
   - [datagutt/node-osmo](https://github.com/datagutt/node-osmo)：TypeScript 库，明确支持 **Osmo Action 3 / 4 / 5** 和 Pocket 3 的 BLE 控制（配对、连接、开始/停止录像、参数设置等）。
   - [yigitkonur/lib-osmo-ble](https://github.com/yigitkonur/lib-osmo-ble)：完整逆向文档 `PROTOCOL.md`（DUML-over-BLE 帧格式、服务/特征 UUID、配对流程、CRC 参数）。
3. **DJI 官方自己开源了 BLE 遥控器 Demo**：[dji-sdk/Osmo-GPS-Controller-Demo](https://github.com/dji-sdk/Osmo-GPS-Controller-Demo)（MIT 协议），ESP32-C6 制作 BLE 遥控器，**支持 Osmo Action 4 / 5 Pro / 6 与 Osmo 360，单击按钮即开始/停止录像**。这是 Action 4 录像控制命令字节的官方权威参考。

---

## 2. 前置条件自查（动手前先确认这两条）

| # | 检查项 | 方法 | 不满足时的出路 |
|---|--------|------|----------------|
| 1 | **手表型号是否支持 CIQ BLE central（扫描/配对）** | 在手机 Connect IQ Store 里打开官方「GoPro® Camera Control」App 的 *Compatible Devices*（兼容设备）页：能列出你的手表型号，即代表具备所需 BLE 能力 | 走第 10 节"备选路线 2"（手机中转） |
| 2 | **相机固件较新、Mimo 不占用连接** | 相机升级固件；使用时确保手机上的 DJI Mimo App 没有连接相机（相机 BLE 同一时间一般只接受一个主机） | 无，属使用习惯问题 |

BLE 能力的大致门槛：`Toybox.BluetoothLowEnergy` 模块自 API 3.1.0 起可用，但本方案用到的扫描/配对/系统级绑定能力（`setScanState`/`pairDevice`/`getBondedDevices`/`setConnectionStrategy`）需要较新的 API（约 4.2.5~5.1.0+），对应 2022 年后发布的较新机型（Fenix 7/8 系列、Epix Gen 2/Pro、Enduro 3、Forerunner 265/965/570、Venu 3、Instinct 2/3、MARQ Gen 2、Descent Mk3 等）。**以第 1 条自查结果为准，不要靠猜。**

允许使用 BLE 的 App 类型（官方文档明示）：Watch App、**Data Field**、Widget、Glance、Background、Audio Content Provider——**数据字段在允许列表里**，这是本方案的关键。

---

## 3. 系统架构

```
┌─────────────────────────── Garmin 手表 ───────────────────────────┐
│  原生运动模式（跑步/骑行/越野…）                                    │
│   └─ 数据屏幕挂载 [DJI AutoRec 数据字段]                        │
│        ├─ 计时开始 onStart/onTimerStart ──→ 发送"开始录像" DUML 命令 │
│        ├─ 计时停止/退出 onStop ──────────→ 发送"停止录像" DUML 命令  │
│        └─ 状态显示：单行「机型前缀 + connecting/retry/connected」或红色        │
│           「Rec 0:15」；振动提示命令结果                                    │
│                    │  BLE central（GATT client）                    │
└────────────────────┼───────────────────────────────────────────────┘
                     │ 写 fff5 (writeWithoutResponse) / 收 fff4 notify
┌────────────────────▼───────────── DJI Osmo Action 4 ──────────────┐
│  GATT 服务 fff0：fff3 / fff4（配对+响应通知）/ fff5（命令下发）      │
│  DUML 协议层 → 相机主控 → 开始/停止录像                              │
└────────────────────────────────────────────────────────────────────┘
```

触发形态选**数据字段**而不是独立 App 的原因：数据字段挂在原生运动模式里，字段随运动计时器的启动/停止收到生命周期回调，天然实现"运动开始→录像、运动结束→停录"，且保留手表原生运动数据页、不需要改变用户的使用习惯。

---

## 4. 核心技术点

### 4.1 Connect IQ BLE 能力与限制

- 需在 `manifest.xml` 声明 **Bluetooth Low Energy 权限**（IDE 项目属性里勾选）。
- `BLE.setDelegate( delegate )` 注册回调（每个 App 只能一个 delegate）：扫描结果 `onScanResults()`、连接/断开、特征值更新 `onCharacteristicUpdated()`。
- 扫描入口：`registerScan()` / `setScanState()`（以所用 SDK 版本为准）；扫描为 **passive**，不可改 active。
- **GATT 访问前必须 `registerProfile()`** 声明要用到的服务/特征 UUID（上限 3 个 profile）——本方案只需 1 个：fff0 服务 + fff4/fff5 特征。
- `pairDevice(scanResult)` 完成配对；**CIQ 会话级配对不跨 App 实例持久**——首次配对成功后系统级 bond 仍在，之后用 `getBondedDevices()`（API 4.2.5+）找回设备 + `setConnectionStrategy()`（API 5.1.0+）自动重连。这是本方案最重要的工程细节，见 6.4。
- **模拟器不能替代真机**：BLE 行为需真机迭代调试。

### 4.2 DJI 官方 "R SDK" 蓝牙协议（最终采用，来自官方开源 Demo）

实现阶段发现 DJI 官方开源了完整的协议文档与参考实现
（[dji-sdk/Osmo-GPS-Controller-Demo](https://github.com/dji-sdk/Osmo-GPS-Controller-Demo)，
MIT，明确支持 **Osmo Action 4 / 5 Pro / 6、Osmo 360**），故放弃最初调研到的
Mimo 逆向 DUML(0x55) 协议（lib-osmo-ble，仅 Pocket 3 逐字节验证），改用官方协议：
无需 PIN 配对、有正式文档、命令字节全部可得（协议参考：上文链接的 dji-sdk/Osmo-GPS-Controller-Demo 仓库）。

**GATT（官方 ble.c / Q&A #1）**：服务 `0xFFF0`；`0xFFF4` notify（收相机数据，写 CCCD
0x0001 订阅）；`0xFFF5` write（发命令，带/不带响应均可，官方按命令类型区分）。

**帧格式（0xAA 帧，全小端）**：

```
[0]SOF=0xAA [1..2]Ver/Length(高6位版本=0,低10位=整帧总长) [3]CmdType(bit5=应答帧,bit4..0=应答类型)
[4]ENC=0 [5..7]RES=0 [8..9]SEQ [10..11]CRC16(覆盖SOF..SEQ) [12]CmdSet [13]CmdID [14..]payload [末4]CRC32(覆盖SOF..DATA)
```

- **CRC16: init `0x3AA3`，poly `0xA001`(反射)，无终值异或**
- **CRC32: init `0x3AA3`，poly `0xEDB88320`(反射)，无终值异或**
- 两个 CRC 参数已用官方 `connect_cmd_frame.txt` 全部 10 个测试帧 + 文档示例帧验证通过
  （验证脚本 `tools/validate_crc.py`）

**关键命令**：

| 功能 | CmdSet/CmdID | payload 要点 |
|------|--------------|--------------|
| 连接请求/应答 | `0x00/0x19` | 33B：device_id(手表侧用 0x12345678 测试值)、mac_len=6+16B 占位 MAC、fw_version=0(免升级弹窗)、conidx、verify_mode(1=首次/0=已配对/2=相机回执)、verify_data、保留 |
| 拍录控制 | `0x1D/0x03` | 9B：device_id=`0x33FF0000`(照抄官方实现)、record_ctrl(0=开始/1=停止)、保留。应答 1B ret_code |
| 按键上报 | `0x00/0x11` | 4B：key_code(1=拍录键)、mode=0x01、key_value=0(短按)。**休眠相机收到拍录键会唤醒并直接开始拍摄** |
| 状态订阅/推送 | `0x1D/0x05`、`0x1D/0x02` | 订阅 push_mode=3, freq=20(固定2Hz)；推送 38B 含相机状态(**0x03=录像中**)、电量、SD 剩余、电源模式(3=休眠) |
| 电源模式 | `0x00/0x1A` | 0=正常 / 3=休眠 |

**连接握手（四步）**：手表发连接请求(verify_mode=1 首次/0 已配对) → 相机立即应答(ret_code) →
相机**主动**发连接请求(verify_mode=2，verify_data 0=允许，device_id 含相机型号，Action 4=0xFF33) →
手表回连接应答(reserved[0]=相机编号，单机=0)。相机型号 device_id 表：Action 4=0xFF33、
Action 5 Pro=0xFF44、Osmo 360=0xFF66、Action 6=0xFF55。

**广播过滤（官方 ble.c）**：厂商自定义数据字节 `[0]=0xAA, [1]=0x08, [4]=0xFA`；
辅以广播名含 "Osmo"。Action 4 的 fff4 只发 0xAA 帧（Action 5 会混发 0x55 帧，忽略即可）。

### 4.3 命令字节确认结果

原计划的 M1"逆向确认"已由官方文档直接解决（见上文 DJI 官方 Demo 仓库的协议文档）。
剩余需真机确认的只有两点（代码已做兜底）：
① CIQ 单次 GATT 写上限 20 字节，27 字节的录像命令帧需分片写入（相机按 SOF 流式重组，
理论上可行）；② 56 字节的状态推送通知在手表 MTU 较小时的分片重组。

---

## 5. 手表端 App 设计（Monkey C）

### 5.1 工程与模块划分

- 工具链：VS Code + Connect IQ SDK（当前 7.x），项目类型 **Data Field**，`minApiLevel` 按目标手表设（建议 ≥ 5.1.0 以获得自动重连策略 API）。
- 权限：Bluetooth Low Energy。

```
shared/source/
  DjiProtocol.mc    — 0xAA 帧编解码 (CRC16/CRC32)、命令构造、状态与机型解析
  CameraClient.mc   — BleDelegate + 状态机：扫描、配对、自动重连、发送队列、心跳
datafield/source/
  DJIControlApp.mc  — AppBase 入口壳（持有 CameraClient 生命周期）
  DJIControlField.mc— DataField 主体：生命周期触发、状态 UI、振动提示
```

### 5.2 骨架代码（示意，API 细节以 SDK 为准）

```monkey_c
using Toybox.BluetoothLowEnergy as BLE;
using Toybox.System;
using Toybox.WatchUi;

const SERVICE_UUID = BLE.stringToUuid("FFF0-0000-1000-8000-00805F9B34FB"); // 以真机发现结果为准
const CHAR_FFF4 = ...;  // 配对 + 响应通知
const CHAR_FFF5 = ...;  // DUML 命令下发 (writeWithoutResponse)

class CamDelegate extends BLE.BleDelegate {
    function onScanResults(scanResults) {
        foreach (r in scanResults) {
            if (r.getLocalName().find("Osmo") != null) {
                BLE.pairDevice(r);          // 首次：相机屏幕确认 PIN
                BLE.setScanState(...);      // 停扫
            }
        }
    }
    function onDeviceConnected(device)      { /* 状态→已连接，可订阅 fff4 */ }
    function onDeviceDisconnected(device)   { /* 状态→重连中；利用 setConnectionStrategy 自动重连 */ }
    function onCharacteristicUpdated(ch, val) {
        // fff4 通知：DUML 响应匹配(同cmdSet/cmdId, flags 0xC0) / 遥测
    }
}

class DJIControlField extends WatchUi.DataField {
    function onStart() {  // 数据页挂载：立即恢复/建立连接（运动前就绪，避免开场延迟）
        BLE.registerProfile( 声明 fff0/fff4/fff5 );
        BLE.setDelegate(new CamDelegate());
        _reconnectOrScan();
    }
    function onTimerStart() {              // ★ 运动计时开始 → 相机开始录像
        _sendWithRetry(RecordCommand.start());
        WakeVibe / 状态刷新;
    }
    function onTimerStop() {               // 计时停止 → 相机停止录像
        _sendWithRetry(RecordCommand.stop());
    }
    function onStop(session) {             // 保存退出：保证已发停止命令
        _flushStopIfPending();
    }
    // 暂停/继续策略可配置：onTimerPause→停录(分段文件)、onTimerResume→再录
}
```

### 5.3 生命周期与时序

| 手表动作 | 数据字段回调 | 相机动作 | 备注 |
|---|---|---|---|
| 进入运动模式选到本字段页 | `onStart()` | — | 此刻开始连接（不是等计时开始） |
| 按下"开始"（计时启动） | `onTimerStart()` | **开始录像** | BLE 已连，写命令延迟约几十~几百 ms，可接受；如需精确对齐后期剪辑 |
| 暂停计时 | `onTimerPause()` | （可配置）停止录像 | Action 4 续录是生成新文件 |
| 恢复计时 | `onTimerResume()` | （可配置）再次开始 | 新文件 |
| 停止并保存 | `onTimerStop()`/`onStop()` | **停止录像** | 双保险：onStop 兜底补发 |

### 5.4 重连与配对持久化（最重要的工程点）

- 首次配对：数据字段里做或配一个一次性 Watch App 做（UI 更好做）：扫描 → `pairDevice` → 相机屏幕输 PIN 确认 → 完成 bond。
- 之后每次运动：`onStart()` 里 `getBondedDevices()` 找 Action 4 直接连；结合 `setConnectionStrategy()` 让系统自动重连；连不上（相机关机/没电）则在字段上显示故障并振动一次，**不阻塞运动记录**。
- 所有 BLE 调用包在异常保护里；任何相机侧失败都只影响录像、绝不影响运动数据。

---

## 6. 相机端准备清单

1. 固件升级到最新。
2. 首次配对时相机屏幕会弹确认/PIN——一次性。
3. 设置：**自动关机改为"从不"或最长**（BLE 连接期间建议不睡）；长时间运动建议 USB 充电宝供电；提前设好录像参数（分辨率/帧率/增稳），手表只管开始/停止。
4. 使用时确保 Mimo App 未连接相机（BLE 单主机）。
5. 存储/电池余量自查：长时录制前在相机屏幕确认（字段上不显示电量/SD）。

---

## 7. 开发里程碑

| 阶段 | 内容 | 产出 | 预估 |
|------|------|------|------|
| M0 | 环境与可行性自查：确认手表在 GoPro 官方 App 兼容列表；装 CIQ SDK；跑通"Hello Data Field"侧载 | 手表上能显示自制数据字段 | 0.5 天 |
| M1 | ~~协议实测~~ **已完成**：协议改用 DJI 官方 R SDK 协议，命令字节全部来自官方文档，CRC 已用官方 11 个测试帧验证（`tools/validate_crc.py`） | 实现代码（`shared/`） | 0（已完成） |
| M2 | 手表端 BLE：profile 注册、扫描/配对/绑定重连、fff5 写入 / fff4 订阅 | **已实现**（`CameraClient.mc`），已在 FR255 + Action 4 验证 | 已完成 |
| M3 | 协议编解码 + 录像命令 + 超时重发 + 状态推送解析 | **已实现**（`DjiProtocol.mc`），已在 FR255 + Action 4 验证 | 已完成 |
| M4 | 数据字段集成：onTimerStart/onTimerStop 触发、状态 UI、振动提示、暂停策略、异常路径（相机关机/断连/没电） | **已实现**（`DJIControlField.mc`），单行状态 UI | 已完成 |
| M5 | 真机长测（跑步实测数周）、边界打磨；Connect IQ Store 上架 | beta 包与商店素材已就绪 | 进行中 |

---

## 8. 测试与验证要点

- M1 抓包链路：Android 开发者选项 →「启用蓝牙 HCI 信息收集日志」→ Wireshark + LTK 解密（或 nRF Sniffer）。
- 每条命令都要做**响应匹配**（flags 0xC0 回包）而非"写了就算成功"；超时 500ms 重发 2 次。
- 真机测试矩阵：冷启动首次配对 / 第二次直接复用 bond / 相机睡眠后唤起 / 运动中断连重连 / 相机没电 / 手表重启后首连 / 暂停-继续多段。
- 验收标准：按下"开始"到相机起录 ≤ 1s；结束到停录 ≤ 1s；10 次运动 0 次漏触发。

## 9. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 手表型号不支持 BLE central | 方案1 不可行 | 第 2 节自查先行；不行转备选路线 2 |
| Action 4 与已验证机型（Pocket 3）协议细节有差异 | 命令无效 | M1 实测 + DJI 官方 demo 源码为准（Action 4 在其支持列表） |
| CIQ 配对不跨实例持久、后台连接被系统调度限制 | 每次运动要重配/连不上 | getBondedDevices + setConnectionStrategy；onStart 提前连接；参考 GoPro 第三方数据字段（Store 已有同类实现）的成熟做法 |
| BLE MTU/写包长度限制 | 帧发不出去 | 开始/停录帧仅 13 字节左右（空 payload），远小于 MTU，无风险；长帧只出现在配对阶段 |
| 相机睡眠/自动关机 | 运动开始时连不上 | 相机设置关闭自动关机；字段状态提示 |

## 10. 备选路线

- **路线 2（保底）：手机中转**。手表数据字段 `Communications.makeWebRequest()` → 手机上自建的小 App（或 Tasker）监听局域网端口 → 手机 BLE 向 Action 4 发 DUML 命令（协议同上，直接移植 node-osmo 逻辑，手机端调试远比手表容易）。手表→手机 HTTP 这一跳在 Garmin Connect Mobile 代理下访问"手机局域网 IP:端口"是社区大量验证过的模式（Home Assistant 手表集成即如此）。缺点：运动必须带手机、两套开发；优点：对手表型号无 BLE 要求。
- **路线 3（非联动，最低成本）：按 DJI 官方 ESP32-C6 Demo 自制一个 BLE 遥控器**（成本几十元，单击即录/停）。但它无法感知手表运动开始/结束，不满足"只操作手表"的核心诉求，仅作为硬件兜底。
- 声控（"开始录制"）：跑步场景不实用，仅列举。

## 11. 参考资料

- Garmin 官方 GoPro 遥控 App（通路的存在性证明 + 兼容设备查询入口）：https://apps.garmin.com/en-US/apps/b6474aef-4b36-46ea-b7e5-6e8612b50e9d
- DC Rainmaker 实测文章：https://www.dcrainmaker.com/2024/08/garmin-watch-gopro-camera-control.html
- CIQ BluetoothLowEnergy API：https://developer.garmin.com/connect-iq/api-docs/Toybox/BluetoothLowEnergy.html
- DJI 官方 BLE 遥控器 Demo（含 Action 4，MIT）：https://github.com/dji-sdk/Osmo-GPS-Controller-Demo
- DUML-over-BLE 逆向协议文档：https://github.com/yigitkonur/lib-osmo-ble/blob/main/PROTOCOL.md
- Action 3/4/5 BLE 控制库（TS）：https://github.com/datagutt/node-osmo
- DJI 协议抓包与 Wireshark dissector：https://github.com/xaionaro/reverse-engineering-dji
