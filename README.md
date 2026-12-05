# Yucca ROM

个人定制 ROM 的成品发布仓库。Actions 在本仓库运行，构建引擎、机型配置和适配资源在私有 `Yucca-ROM-Core` 中维护。

## 支持机型

| Actions 入口 | 支持机型 | 成品 |
| --- | --- | --- |
| [小米 ROM](https://github.com/yucca-a/Yucca-ROM/actions/workflows/xiaomi.yml) | Xiaomi 17 / 15 / 14 系列及列表中的 T 系列机型 | Recovery / Fastbootd 两用包 |
| [红米 ROM](https://github.com/yucca-a/Yucca-ROM/actions/workflows/redmi.yml) | REDMI K90 / K80 / Turbo 5 / Turbo 4 系列 | Recovery / Fastbootd 两用包 |
| [三星 ROM](https://github.com/yucca-a/Yucca-ROM/actions/workflows/samsung.yml) | Galaxy S23 / S24 / S25 系列；国行移植与定制 Recovery 需对应机型适配 | Recovery / Fastbootd / Odin 统一包 |

## Yucca 高级设置（三星）

三星 ROM 支持可选注入 **Yucca 设置**（默认隐藏桌面图标，在「设置 → 关于手机 → 软件信息」连续点击 7 次「内核版本」即可开启）。绝大多数开关**即时生效、无需重启**：

- **全生态跨平台互传**：原生快速分享界面直连 **Apple 隔空投送（AirDrop）** 与 **国产互传联盟（小米 / OPPO / vivo / 荣耀）** 双向收发，同屏发现无需第三方工具，并锁定国际版快速分享通道避免被覆盖。
- **NFC 门禁卡与快捷工具**：内置增强型 NFC 模拟卡管理（支持卡面自定义、置顶排序、快捷面板开关与读卡器校验），兼顾日常门禁模拟体验。
- **后台保活与系统优化**：内置 **FCM 推送保活（fcm-keeper）** 与近期任务常驻锁定上限解除；完整 Knox 修复（支持安全文件夹、三星健康、三星云、Knox Matrix、Samsung Flow、SmartThings 等）；底层快充温控优化（45°C 安全阈值保护）、自适应色调、AOD 锁屏壁纸、定时开关机、仅 LTE / 仅 5G、VoIP 音量增强、任意第三方字体与系统通话录音。
- **影像与旗舰特性下放**：相册 / 笔记旗舰功能解锁、相机旗舰特性全家桶、10-bit LOG 录像、S23 系列原生音频橡皮擦（Audio Eraser）及 S23 Ultra Wi-Fi 7 支持。
- **状态栏与锁屏定制**：三合一状态栏图标、时钟秒显 / 农历 / 时辰 / 一键模板预设、实时网速与电量样式、锁屏实时充电功率（W）、锁屏动态天气特效、自定义运营商与快捷面板精简。
- **生态与纯净体验**：应用商店切换更新源与去广告、Galaxy Watch 跨区配对与断连防耗电、主题商店无限试用、禁用截屏限制与 AI 绘图水印、常用地图及第三方应用开屏与信息流去广告。

> **说明与激活方式**
> - Yucca 设置属于高级赞助功能（**一机一码、在线数字签名激活**，激活后本地持久生效），赞助 **≥ ¥48.88** 即可解锁；赞助后请凭**支付订单号**与设备序列号加入 QQ 群 **`1087014632`** 联系群主获取激活码。
> - 受不同固件版本差异影响，极个别功能可能会暂时失效；本项目并非一次性发布，而是会**持续更新维护与适配修复**，遇到问题可入群反馈并耐心等待后续更新。

<details>
<summary>点击展开赞赏码（支付宝 / 微信）</summary>
<br>
<table>
  <tr>
    <td align="center"><b>支付宝</b></td>
    <td align="center"><b>微信赞赏</b></td>
  </tr>
  <tr>
    <td align="center"><img src=".github/assets/alipay.png" width="200" height="200" alt="支付宝赞赏码" /></td>
    <td align="center"><img src=".github/assets/wechat.jpg" width="200" height="200" alt="微信赞赏码" /></td>
  </tr>
</table>
</details>

## 使用方式

1. 打开对应 Actions，点击 **Run workflow**，选择机型和选项。
2. 「加密Data」勾选为加密版，取消勾选为解密版；每次只构建所选版本，同版本重新构建会自动原地覆盖已有 Release 资产。
3. 完成后在 [Releases](https://github.com/yucca-a/Yucca-ROM/releases) 下载对应成品。分卷包请同时下载逐卷校验与合并脚本。

支持 Official / Ext4 / F2FS 格式选项；精简、APK 注入、KernelSU 与 Yucca 设置按需选择。

## 维护配置

- Secret `CORE_READ_TOKEN`：读取私有核心仓库及其 Release 资源。
- Secret `SAMSUNG_OTA_PRIVATE_KEY`：三星 Recovery 安装包签名。
- 变量 `CORE_REF`：固定核心仓库提交。

Fork 不会继承私有源码或读取凭据。公开日志只显示构建状态，失败诊断加密保存。

> 仅适用于已解锁 Bootloader 的设备。刷机有风险，请备份重要数据。

## License

[AGPL-3.0](LICENSE)
