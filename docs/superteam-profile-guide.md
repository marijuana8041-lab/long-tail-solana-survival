# Superteam Earn 人才主页 + CoinGecko Analyst Key 操作说明

> 目的：拿到免费的 CoinGecko Analyst API key（500k 调用、500 RPM，用到 12 月 31 日），
> 让 Long Tail 作品用上 pro API 和专属端点（megafilter 等）。
> 申领截止：**2026-12-12 23:59 UTC（北京时间 12-13 07:59）**，以较早的 12-12 为准，别拖。
> 全程免费，不用绑卡、不用付费。不要把任何密码、助记词、API key 发到聊天里。

## 第 1 步：创建 Superteam Earn 人才主页（约 10 分钟）

1. 打开 <https://superteam.fun>，点右上角 **Sign In / Get Started**。
   - 可用 Google 账号直接登录（建议用 marijuana8041@gmail.com，和报名邮箱一致），
     或用 Solana 钱包登录。
2. 登录后进 **Earn → Profile（个人主页）**，点 **Edit Profile / Complete Profile**，
   把主页填完整（带 * 的必填）：
   - **用户名 username**：起一个，保存后主页地址就是
     `https://superteam.fun/earn/talent/<你的用户名>`（这个链接申领表要填）。
   - **姓名、头像**：填真实姓名或常用名，传一张头像。
   - **技能 Skills**：加 `Solana`、`Data Analysis`、`Python`、`API` 等。
   - **个人简介 Bio**：一两句，例如写 Solana Launchpad Survival Tracker 这个项目。
   - **链接**：GitHub 填 `https://github.com/marijuana8041-lab`；
     有 X 就填 X 账号。
   - **所在地 Location**：China。
   - **收款钱包 Payout wallet**：填 Solana 收款地址（领奖用）：
     `5nwkQuf8vi5yrBca2NaxBCGj1p7wjvDtuxio9L3n4uJm`（Bitget Solana 地址）。
3. 点 **Save**，打开主页链接确认能正常访问（不要 404）。
   注意：之前代理注册的 agent 用户名 `muse-calmodd-agent-moccasin-40` 打开是 404，
   那不是人才主页，不能用，必须新建上面这个。

## 第 2 步：填 CoinGecko Analyst Key 申领表（约 3 分钟）

1. 打开 <https://tally.so/r/4arjxO>。
2. 按下面填：
   - 邮箱：`marijuana8041@gmail.com`
   - GitHub：`https://github.com/marijuana8041-lab`
   - 国家/地区：China
   - 赛道 Track：`Analytics, Data & Media`
   - Superteam Earn 人才主页链接：第 1 步保存下来的那个地址
3. 提交。Key 会发到邮箱（一般 1 天内）。

## 第 3 步：告诉我一声

主页建好后，把主页链接发给我就行。Key 到了也不用贴到聊天里，
我会告诉你怎么把它放进本地 `.env`（只存本机，绝不进仓库）。

## 如果不做这一步会怎样

MVP 不依赖这个 key，可以继续做、可以提交。但没有 key 的代价是实测到的：
公开 API 的链上端点会间歇性 401（12-07 new_pools 失败、12-09 trending 失败，
pool 详情端点直接 401），纵向追踪只能用弱信号，快照偶尔缺一块数据。
有 key 后这些全通，还能用 megafilter 等专属端点。

## 提交时还要你做的事（12 月 16 日 07:59 CST 前）

- 在 Superteam Earn 的 Long Tail 赛道页面亲自点提交（Earn 提交是 human-only，
  代理不能代交）：交仓库链接、演示视频链接、项目介绍。
- 演示视频（≤3 分钟）还没录：可用手机录屏演示仪表盘 + 讲 3 句话即可，
  录好传 YouTube（设为不公开、知道链接的人可看就行）或 Loom。
- 在 X 发一条项目介绍，@coingecko_api 和 @superteam（清单要求）。
