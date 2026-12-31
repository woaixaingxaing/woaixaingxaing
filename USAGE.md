# 用 GitHub 贡献记录生成城市图

[这张城市图](islands/metropolis.svg)由 [commit-diorama](https://github.com/chunxubioinfor/commit-diorama) 的现代都市主题（`metropolis`）生成。仓库只更新这一张 SVG。渲染在 GitHub Actions 中完成，无需本地安装。

## 在自己的主页使用

1. 使用与 GitHub 用户名同名的公开仓库，保留已有介绍。此工作流以 `main` 为默认分支。
2. 将 [islands.yml](.github/workflows/islands.yml) 复制到自己仓库的 `.github/workflows/islands.yml`。默认读取仓库所有者的贡献记录。需要启用 GitHub Actions，允许工作流使用内置令牌写入仓库内容，并允许所引用的两个 Action。无需填写个人令牌。
3. 在 Actions 中选择 **Contribution city**，点击 **Run workflow**，选中 `main` 并运行。成功后确认仓库中已生成 `islands/metropolis.svg`。
4. 在根目录 README.md 中加入以下示例。图片路径相对于仓库根目录，不需要改用户名。

```markdown
![现代都市 · GitHub 年度贡献记录](./islands/metropolis.svg)
```

本仓库还把城市图链接到本说明。若直接复用本仓库的 README，请同步复制 USAGE.md 并修改链接中的账号和仓库名。

## 天气与昼夜

本页使用[天气版 Fork](https://github.com/woaixaingxaing/commit-diorama)，将 [Open-Meteo](https://open-meteo.com/) 的当前天气、昼夜和气温绘制到城市图中。天气数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。页面展示上次生成的结果。

在仓库 Settings → Secrets and variables → Actions 添加仓库 Secret `WEATHER_LOCATION`，填入城市中心的纬度和经度，例如 `52.52,13.41`。运行时会向 Open-Meteo 发送保留两位小数的坐标。公开图仅展示天气和温度。未配置或请求失败时显示原版城市。复用时请保留天气来源链接。

## 更新与排查

- 每小时第 23 分钟计划运行，实际时间可能延迟。也可按第 3 步手动刷新。图片无变化时不会新增提交。
- 图片缺失时，先查看最近一次运行结果，确认文件名、大小写和 README 路径一致。
- 如果生成成功但推送失败，检查工作流写权限和分支规则。要求通过拉取请求合并的仓库需要调整发布步骤，保留原有分支保护。
