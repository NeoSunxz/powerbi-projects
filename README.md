# powerbi-projects

多个 Power BI 项目文件的集中存放仓库。每个子目录是一个独立项目。

## 结构

```
powerbi-projects/
├── <项目名>/              # 一个项目一个目录
│   ├── <项目名>.pbip      # Power BI 项目文件（文本格式，可 diff）
│   ├── <名称>.SemanticModel/   # 语义模型：TMDL 定义
│   ├── <名称>.Report/          # 报表：PBIR 定义
│   └── README.md          # 这个项目的数据源、业务口径、负责人
└── .gitignore
```

## 使用

新建项目：在仓库根目录建一个以项目名命名的目录，用 Power BI Desktop 另存为 `.pbip` 格式（**不要**存 `.pbix`，二进制无法 diff、无法 review）。

然后提交：

```sh
git add <项目名>/
git commit -m "feat(<项目名>): 初始化项目"
git push
```

## 约定

- **只提交文本格式**：`.pbip` + TMDL + PBIR。`.pbix` 被忽略。
- **不提交数据缓存和本地设置**：`.pbi/localSettings.json`、`cache.abf` 等已在 `.gitignore` 中排除。
- **不提交任何真实凭据**：数据源连接串里的密码、密钥一律留空或指向本地配置。
- **每个项目一个 README**：写清数据源、刷新方式、指标口径和负责人，方便接手。
