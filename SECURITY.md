# 安全说明（SECURITY）

## 支持范围

本项目是课程论文复现项目，只在本地运行，不对外提供服务。安全相关的关注点是
**依赖供应链**与**外部数据下载**。

| 版本 | 支持状态 |
|---|---|
| `v1.0.0` 及以后 | 接收报告 |
| 更早的提交 | 不单独维护，请对照最新 `main` |

## 报告问题

发现依赖漏洞、恶意数据源或不安全的默认配置时：

1. 不要在公开 Issue 中贴出可被利用的细节；
2. 通过 GitHub 的 **Security → Report a vulnerability**（私有报告）提交；
3. 或在课程群内直接联系仓库所有者 `@echo93723`。

会在 3 个工作日内确认，修复后在本文件记录。

## 本项目的安全设计

- **无密钥**：项目不调用任何需要凭据的服务。`OPENML_API_KEY` 在 `.env.example` 中
  仅为占位，OpenML 公开数据接口无需鉴权即可下载。
- **只用官方数据源**：数据仅从 `https://www.openml.org` 下载，`data.py` 中硬编码的
  两个 URL 模板不接受用户输入，不存在任意 URL 拉取风险。
- **不执行下载内容**：下载的是 ARFF 文本，用 `scipy.io.arff` 解析为 DataFrame，
  不做反序列化（不使用 `pickle` / `torch.load` 加载外部文件）。
- **不提交敏感数据**：两个数据集均为公开基准，不含个人信息；`.gitignore` 排除
  `data/raw/`、`.env`、`*.pt`。
- **CI 最小权限**：`.github/workflows/ci.yml` 声明 `permissions: contents: read`，
  不使用 Secrets，不在 CI 中执行训练。

## 已知限制

- 依赖版本以 `requirements.txt` 锁定，但未做哈希校验（`--require-hashes`）。
- PyPI 上的 `pytabkit` 为作者官方发行版，若上游被投毒，本项目无法自行发现。
