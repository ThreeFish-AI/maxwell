import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg'); // jpeg 显著快于 png（无透明需求）
Config.setOverwriteOutput(true);
// —— 交付硬化（B 站/YouTube）——
Config.setCodec('h264'); // 平台通吃；h265 经平台二压反而更差
Config.setCrf(18); // h264 视觉无损档
Config.setPixelFormat('yuv420p'); // 兼容基线（yuv444p 部分解码器不支持）
Config.setColorSpace('bt709'); // 不写明，播放器会按高清默认的矩阵去解，图标的橙会偏
Config.setAudioCodec('aac');
Config.setAudioBitrate('192K'); // 单人旁白透明
Config.setEnforceAudioTrack(true); // 缺音频也出静音轨，防平台拒收无音轨文件
Config.setJpegQuality(90); // 终渲；草渲看各集 pipeline.toml 的 render.draft_jpeg_quality
// —— 三维多灯叠拍 ——
Config.setChromiumOpenGlRenderer('angle'); // 不指定会退到软件渲染，慢几十倍
Config.setDelayRenderTimeoutInMilliseconds(120000); // 第一帧要装字体、搭布景、编译着色器
Config.setConcurrency(3); // 一帧叠 128 盏灯，显卡是瓶颈，再多开只会互相抢；换了机器先跑 remotion benchmark 再定
