# Belmo Vercel 留言板

部署：
1. 把本目录所有文件上传到 GitHub 仓库。
2. 在 Vercel 导入该仓库并部署。
3. 在 Vercel Marketplace 添加 Neon PostgreSQL，并连接到本项目。
4. 在 Vercel → Project → Settings → Environment Variables 设置：
   - SECRET_KEY：长随机字符串
   - ADMIN_PASSWORD：管理员登录密码
   - DATABASE_URL：PostgreSQL 连接字符串（Neon 自动注入时无需重复设置）
5. 若 Neon 提供的连接变量名为 POSTGRES_URL，本程序也会自动读取。
6. 保存变量后重新部署。

功能：留言、搜索、分页、点赞、管理员登录/删除、访问统计、今日访问、运行信息、/health、/api/server。
Vercel 是 Serverless 环境，留言和统计保存在 PostgreSQL，不使用临时 SQLite 文件。
