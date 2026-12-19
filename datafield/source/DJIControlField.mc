// ============================================================================
// DJIControlField.mc — DJI Action 4 拍录联动数据字段
//
// 用法: 把本字段添加到运动模式的数据页。字段自动连接相机。
//   运动计时开始  → 相机开始录像
//   计时结束/保存 → 相机停止录像
//   计时暂停/恢复 → 相机不受影响, 继续录制
// 运动中把本字段页保持在屏幕上即可; 不用时相机可正常手动操作。
// ============================================================================

import Toybox.WatchUi;
import Toybox.Graphics;
import Toybox.System;
import Toybox.Attention;
import Toybox.Activity;
import Toybox.Lang;

class DJIControlField extends WatchUi.DataField {

    var mClient;
    var mStatus;       // 最近一次 1D02 相机状态
    var mStateText;
    var mModelText;    // 机型缩写 (A4/A5P/A6/360); 未识别留空
    var mDiagModel;    // 诊断: 机型值变化时打印一次
    var mRecordMsg;    // 最近一次命令结果提示
    var mPendingVibe;  // 延后振动: 1=成功/连接, -1=失败

    function initialize(client) {
        WatchUi.DataField.initialize();
        mStateText = "INIT";
        mModelText = "";
        mDiagModel = -1;
        mRecordMsg = "";
        mPendingVibe = 0;
        mClient = client; // CameraClient 由 DJIControlApp (AppBase 壳) 创建并传入
    }

    // ---- CameraClient 监听回调 ----

    // ★ BLE 回调链内禁止 vibe/WatchUi 调用 (FR255 原生崩溃, 与 TestApp 同根因)
    // 只更新变量; 数据字段由系统每秒自动重绘, 振动延后到 onUpdate (UI 上下文) 触发
    function onCameraState(state as Number) {
        mStateText = stateText(state);
        if (state == CAM_READY) {
            mPendingVibe = 1;
        } else if (state == CAM_FAILED) {
            mPendingVibe = -1;
        }
    }

    function onCameraStatus(status as Dictionary) {
        mStatus = status;
    }

    function onRecordResult(success as Boolean, msg as String) {
        mRecordMsg = success ? "OK" : ("ERR " + msg);
        mPendingVibe = success ? 1 : -1;
    }

    // 握手识别到机型 (保留回调作为通知, 但绘制不依赖它: 握手时本字段可能尚未
    // 创建/就绪, 回调会静默丢失。实际显示改由 onUpdate 从 client 拉取机型)。
    function onCameraModel(model as Number) {
        mModelText = modelText(model);
    }

    function modelText(model as Number) as String {
        if (model == DJI_MODEL_A4)   { return "A4"; }
        if (model == DJI_MODEL_A5P)  { return "A5P"; }
        if (model == DJI_MODEL_A6)   { return "A6"; }
        if (model == DJI_MODEL_360)  { return "360"; }
        return ""; // 未知机型留空, 不把 "DJI" 字样加回屏幕
    }

    function vibe(ok as Boolean) {
        try {
            if (ok) {
                Attention.vibrate([new Attention.VibeProfile(70, 90)]);
            } else {
                Attention.vibrate([new Attention.VibeProfile(100, 250),
                    new Attention.VibeProfile(100, 250)]);
            }
        } catch (e) {
            // 个别设备/场景不支持振动, 忽略
        }
    }

    function stateText(state as Number) as String {
        // 连接过程统一显示 connecting, 失败显示 retry, 就绪显示 connected。
        // 不再暴露 SCAN/CONN/SETUP 等内部步骤 (用户看不到进度细节, 只要一个明确状态)。
        if (state == CAM_FAILED) {
            return "retry";
        }
        if (state == CAM_READY) {
            return "connected";
        }
        return "connecting";
    }

    // 系统每秒调用 (字段可见时): 驱动客户端心跳 (重发/超时/队列兜底)
    function compute(info as Activity.Info) as Void {
        mClient.onCompute();
    }

    // ---- 数据字段生命周期 → 相机命令 ----
    // 计时开始/结束联动录像; 暂停/恢复不动作 (用户要求: 暂停不停止录像)

    function onTimerStart() as Void {
        mClient.startRecording();
    }

    function onTimerStop() as Void {
        mClient.stopRecording();
    }

    // ---- 绘制 ----

    function onUpdate(dc as Graphics.Dc) as Void {
        // 振动延后到 UI 绘制上下文触发 (回调链内调用会原生崩溃)
        try {
            if (mPendingVibe != 0) {
                var v = mPendingVibe;
                mPendingVibe = 0;
                vibe(v == 1);
            }
        } catch (e) {
            System.println("DJI: 振动异常 " + e.getErrorMessage());
        }
        dc.clear();
        var w = dc.getWidth();
        var h = dc.getHeight();
        var cx = w / 2;

        // 机型缩写: 直接从 client 拉取 (不依赖握手时的回调时序), 合并进中部状态行显示
        var model = mClient.getCameraModel();
        // 诊断: 机型值变化时打印一次 (不刷屏)
        if (model != mDiagModel) {
            mDiagModel = model;
            System.println("DJI: 机型拉取 model=" + model + " text=" + modelText(model));
        }
        var mtxt = (model != DJI_MODEL_UNKNOWN) ? modelText(model) : "";
        var prefix = (mtxt.length() > 0) ? (mtxt + " · ") : ""; // 中点分隔: A4 · connected

        var recording = mClient.isRecording();
        var state = mClient.getState();

        // 中部: 单一状态大字 (不再显示 DJI 字样, 只保留连接/录制状态)
        //   录制中  -> Rec + 时长
        //   失败    -> retry
        //   已连接  -> connected
        //   连接中  -> connecting
        var midY = h / 2 - 16;
        if (recording) {
            // Rec + 录制时长 (时长来自相机状态推送, 无推送时只显示 Rec)
            dc.setColor(Graphics.COLOR_RED, Graphics.COLOR_BLACK);
            dc.fillRectangle(cx - 46, midY + 4, 10, 10);
            dc.drawText(cx - 26, midY, Graphics.FONT_TINY, "Rec",
                Graphics.TEXT_JUSTIFY_LEFT);
            var t = -1;
            if (mStatus != null && mStatus.get(:recordTimeSec) != null) {
                t = mStatus.get(:recordTimeSec);
            }
            if (t >= 0) {
                dc.drawText(cx + 18, midY, Graphics.FONT_XTINY, fmtTime(t),
                    Graphics.TEXT_JUSTIFY_LEFT);
            }
        } else {
            // 未录制: 显示连接状态 (connecting / retry / connected)
            var color = Graphics.COLOR_DK_GRAY;
            if (state == CAM_READY) {
                color = Graphics.COLOR_WHITE;
            } else if (state == CAM_FAILED) {
                color = Graphics.COLOR_RED;
            }
            dc.setColor(color, Graphics.COLOR_BLACK);
            var just = Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER;
            var yc = h / 2; // 垂直中心 (VCENTER 下 y 即文字中心, 不偏上)
            if (prefix.length() > 0) {
                // A4 前缀用更小的 XTINY, 状态字保持 TINY; 两段各自定位使整行水平居中。
                // XTINY 字高比 TINY 小, VCENTER 下基线偏高, 前缀下移 2px 使视觉齐平。
                var wPrefix = dc.getTextWidthInPixels(prefix, Graphics.FONT_XTINY);
                var wState = dc.getTextWidthInPixels(mStateText, Graphics.FONT_TINY);
                dc.drawText(cx - wState / 2, yc + 2, Graphics.FONT_XTINY, prefix, just);
                dc.drawText(cx + wPrefix / 2, yc, Graphics.FONT_TINY, mStateText, just);
            } else {
                dc.drawText(cx, yc, Graphics.FONT_TINY, mStateText, just);
            }
        }
    }

    function fmtTime(sec as Number) as String {
        var m = sec / 60;
        var s = sec % 60;
        return m + ":" + (s < 10 ? "0" + s : "" + s);
    }
}
