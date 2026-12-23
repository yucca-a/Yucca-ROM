# Meridian OS

个人维护的定制 ROM 成品发布仓库（原 Yucca ROM），面向小米、红米与三星旗舰机型，成品统一发布在 [Releases](https://github.com/yucca-a/MeridianOS/releases)。

## 支持机型

| 品牌 | 支持机型 | 成品形态 |
| --- | --- | --- |
| 小米 | Xiaomi 17 / 15 / 14 系列（含对应 T 系列机型） | Recovery / Fastbootd 两用包 |
| 红米 | REDMI K90 / K80 / Turbo 5 / Turbo 4 系列 | Recovery / Fastbootd 两用包 |
| 三星 | Galaxy S23 / S24 / S25 系列（港版 / 韩版 / 欧版）、Galaxy Z Fold6（欧版） | Recovery / Fastbootd / Odin 统一包 |

## 核心特性（开箱内置）

- **内置 KernelSU 默认激活**：默认集成 KernelSU 与管理器，开机即获完整 Root 环境，无需手动修补或二次刷入。
- **彻底去除 Google FRP 锁**：底层解除重置后谷歌账号验证锁，刷机或双清前无需担心忘记退出 Google 账号导致无法进入系统或禁止安装应用。
- **去除企业监管与深度精简**：默认移除 KME / 企业远程监管组件及系统预装臃肿应用与广告服务，开机更纯净省电。
- **全系真 One UI 9.0 国行本地化（三星）**：支持港版 / 韩版 / 欧版直刷国行本地化特性（智能管理器、国行拨号与信息、通话录音、节假日日历、国行三星键盘与搜狗词库、乐播投屏、游戏助推器等），并配套自研原生 Rust Recovery —— [Meridian Recovery](https://github.com/yucca-a/Meridian)。
- **实用工具预装可卸载**：默认预置常用工具（Via、CyIME、FlClash 等），均可像普通应用一样随时自由卸载。

## Yucca 设置-Samsung

三星 ROM 内置 **Yucca 设置-Samsung**（默认隐藏桌面图标，在「设置 → 关于手机 → 软件信息」连续点击 7 次「内核版本」即可开启）。绝大多数开关**即时生效、无需重启**：

- **全生态跨平台互传**：原生快速分享界面直连 **Apple 隔空投送（AirDrop）** 与 **国产互传联盟（小米 / OPPO / vivo / 荣耀）** 双向收发，同屏发现无需第三方工具，并锁定国际版快速分享通道避免被覆盖。
- **NFC 门禁卡与快捷工具**：内置增强型 NFC 模拟卡管理（支持卡面自定义、置顶排序、快捷面板开关与读卡器校验），兼顾日常门禁模拟体验。
- **后台保活与系统优化**：内置 **FCM 推送保活（fcm-keeper）** 与近期任务常驻锁定上限解除；完整 Knox 修复（支持安全文件夹、三星健康、三星云、Knox Matrix、Samsung Flow、SmartThings 等）；底层快充温控优化（45°C 安全阈值保护）、自适应色调、定时开关机、仅 LTE / 仅 5G、VoIP 音量增强、任意第三方字体与系统通话录音。
- **影像与旗舰特性下放**：相册 / 笔记旗舰功能解锁、相机旗舰特性全家桶、10-bit LOG 录像、**S23 系列完美移植 Wi-Fi 7** 与原生音频橡皮擦（Audio Eraser）。
- **状态栏与锁屏定制**：三合一状态栏图标、时钟秒显 / 农历 / 时辰 / 一键模板预设、实时网速与电量样式、锁屏实时充电功率（W）、锁屏动态天气特效、自定义运营商与快捷面板精简。
- **生态与纯净体验**：应用商店切换更新源与去广告、Galaxy Watch 跨区配对与断连防耗电、主题商店无限试用、禁用截屏限制与 AI 绘图水印、常用地图及第三方应用开屏与信息流去广告。

> **说明与激活方式**
> - Yucca 设置属于高级赞助功能，采用**在线数字激活（一机一码）**——**一次激活，后续重刷或恢复后联网即可自动激活**。赞助 **≥ ¥48.88** 即可解锁；无需提供序列号，赞助后直接发送**捐赠截图**至 QQ 群 **`1087014632`** 联系群主领取激活码。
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

## 获取方式

前往 [Releases](https://github.com/yucca-a/MeridianOS/releases) 按机型选择对应版本的「加密Data」或「解密Data」刷机包，具体解压与刷入步骤见各机型发布页说明。

> **刷机注意事项**
> - 仅适用于已解锁 Bootloader 的设备。刷机有风险，请提前备份重要数据。
> - 刷机完成后若**卡在开机第一屏**或无法正常进系统，请进入 **Recovery 执行双清（格式化 Data / 恢复出厂设置）** 后再重启。
> - **三星机型必看**：进入 **Recovery / Download（挖煤）** 等模式时**必须使用数据线连接电脑**，仅按机身按键无法进入。

## License

[AGPL-3.0](LICENSE)
