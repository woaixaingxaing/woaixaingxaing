# 用 GitHub 贡献记录生成城市图

[这张城市图](islands/metropolis.svg)由 [commit-diorama](https://github.com/chunxubioinfor/commit-diorama) 的现代都市主题（`metropolis`）生成。仓库只更新这一张 SVG。渲染在 GitHub Actions 中完成，无需本地安装。

## 在自己的主页使用

1. 使用与 GitHub 用户名同名的公开仓库，保留已有介绍。此工作流以 `main` 为默认分支。
2. 先复制整个 [city](city/) 目录至仓库根目录，再将 [islands.yml](.github/workflows/islands.yml) 复制到自己仓库的 `.github/workflows/islands.yml`。默认读取仓库所有者的贡献记录。需要启用 GitHub Actions，允许工作流使用内置令牌写入仓库内容，并允许 checkout 和仓库内的 Action。无需填写个人令牌。
3. 在 Actions 中选择 **Contribution city**，点击 **Run workflow**，选中 `main` 并运行。成功后确认仓库中已生成 `islands/metropolis.svg`。
4. 在根目录 README.md 中加入以下示例。图片路径相对于仓库根目录，不需要改用户名。

```markdown
![现代都市 · GitHub 年度贡献记录](./islands/metropolis.svg)
```

本仓库还把城市图链接到本说明。若直接复用本仓库的 README，请同步复制 USAGE.md 并修改链接中的账号和仓库名。

## 天气与昼夜

顶部中央显示北京时间的图片生成时间（精确到秒）、星期与节日，刷新时更新。小钟时针和分针标记生成时刻，秒针从生成秒数起每秒跳一格，循环播放，不校准设备时间。左下角为天气来源与气温报告时间，两者可能不同。天气栏的 SVG 图标随天气和昼夜变化。左上角可能有高楼遮挡时，天气栏自动移到左下方。

固定节日按公历标注。2027 年假期依据[国务院办公厅通知](https://www.forestry.gov.cn/lyj/1/szxx/20261105/695102.html)，元宵、三月三等日期依据[公历农历对照表](https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/2027.pdf)。跨年夜等纪念日不表示放假。后续年份需补充当年假期和农历日期。

日出时进入白天，日落时进入夜间，采用当地当日数据，备用模型使用当地昼夜标记。白天晴、多云、阴时每隔 36、44、52 秒分别飞过 5、4、3 只鸟，每次约 10 秒。夜间、雨雪、雷暴、雾天或天气现象未知时不显示飞鸟。昼夜和天气随工作流更新。

生成器已随仓库提供，见[本地 Action](city/action.yml) 和 [MIT 许可](city/LICENSE)。未配置天气时仍显示城市与生成时间。天气为可选功能。在仓库 Settings → Secrets and variables → Actions 设置以下仓库 Secret，无需天气 API Key。

- `WEATHER_STATION` 填写[中央气象台](https://www.nmc.cn/)对应城市的站点代码。
- `WEATHER_DISTRICT` 填写 [UAPI](https://uapis.cn/docs/api-reference/get-misc-weather) 六位区划代码。两路实况按北京时间取较新的气温，同刻优先中央气象台。天气现象取自有效的 UAPI 报告。图中时间对应气温。城市和区县可能不在同一观测点。
- `WEATHER_LOCATION` 填写备用纬度和经度，例如 `52.52,13.41`。两路实况均无效或超过 90 分钟时使用 [Open-Meteo](https://open-meteo.com/) 模型数据（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。全部失败时显示原版城市。

运行时向对应服务发送站点代码、区划代码或两位小数坐标，图片不展示地名或坐标。页面展示上次运行的结果，并非连续更新。复用时请保留来源链接。

## 更新与排查

- 每 15 分钟（每小时第 8、23、38、53 分钟）计划运行，实际时间可能延迟。也可按第 3 步手动刷新。图片无变化时不会新增提交。
- 图片缺失时，先查看最近一次运行结果，确认文件名、大小写和 README 路径一致。
- 如果生成成功但推送失败，检查工作流写权限和分支规则。要求通过拉取请求合并的仓库需要调整发布步骤，保留原有分支保护。
