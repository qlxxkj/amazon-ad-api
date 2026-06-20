
# Amazon Advertising API 管理工具

通过 Codex 调用亚马逊广告 API，实现广告数据获取、分析和活动管理。

## 项目结构

```
amazon-ad-api/
├── main.py           # 主入口，命令行交互
├── client.py         # API 客户端封装
├── analyzer.py       # 数据分析模块
├── auth.py           # LWA 认证管理
├── config.py         # 配置
├── refresh_token.py  # 获取 Refresh Token 工具
├── requirements.txt  # Python 依赖
├── .env.example      # 环境变量模板
└── README.md         # 本文档
```

## 功能清单

### 1. 广告活动管理
- 列出所有广告活动（支持按状态筛选）
- 创建/更新/暂停/启用/删除广告活动
- 查看活动详情

### 2. 广告组管理
- 获取广告活动下的广告组列表

### 3. 关键词管理
- 列出关键词
- 批量添加关键词（支持竞价设置）
- 更新关键词竞价
- 批量删除关键词

### 4. 广告数据获取与分析
- 获取广告报告（Campaign / Ad Group / Keyword / Product）
- 自动计算核心指标：ACOS、ROAS、CTR、CVR、CPC
- 导出 CSV 报告

### 5. 优化建议
- 高 ACOS 关键词识别
- 零展示关键词检测
- 低点击率广告提醒
- 预算浪费风险评估

## 快速开始

### 第一步：安装依赖

```powershell
cd E:\codex\amazon-ad-api
pip install -r requirements.txt
```

### 第二步：配置 Amazon Advertising API 凭证

#### 2.1 注册开发者账号

1. 登录 [Amazon Seller Central](https://sellercentral.amazon.com/)
2. 进入 Apps & Services → Your Services → Register a New App
3. 填写应用信息，获取 **LWA Client ID** 和 **Client Secret**

#### 2.2 创建 LWA Security Profile

1. 访问 [Amazon Developer](https://developer.amazon.com/)
2. 创建 Login with Amazon (LWA) Security Profile
3. 记下 Client ID 和 Client Secret

#### 2.3 获取 Refresh Token

```powershell
# 先复制配置模板
copy .env.example .env

# 编辑 .env 文件，填入 LWA_CLIENT_ID 和 LWA_CLIENT_SECRET

# 浏览器打开以下链接（替换 YOUR_CLIENT_ID）
# https://www.amazon.com/ap/oa?client_id=YOUR_CLIENT_ID&scope=profile&response_type=code&redirect_uri=https://localhost

# 登录后复制 URL 中的 code 参数
python refresh_token.py --code YOUR_CODE

# 将输出的 Refresh Token 填入 .env 文件
```

#### 2.4 完整 .env 示例

```env
LWA_CLIENT_ID=amzn1.application-oa2-client.xxxxx
LWA_CLIENT_SECRET=xxxxx
REFRESH_TOKEN=amzn1.oa2-rr.xxxxx
SELLER_ID=YOUR_SELLER_ID
REGION=US
```

### 第三步：开始使用

```powershell
# 查看帮助
python main.py --help

# 列出广告活动
python main.py list

# 分析最近 7 天的广告数据
python main.py analyze

# 交互模式（推荐新手使用）
python main.py interactive

# 导出报告
python main.py report --days 14

# 创建广告活动
python main.py create --name "Summer Sale" --budget 20

# 暂停活动
python main.py pause B0123456789

# 列出某活动的关键词
python main.py keywords B0123456789 --action list

# 添加关键词
python main.py keywords B0123456789 --action add -k "running shoes:PHRASE:0.8"
```

## 核心指标说明

| 指标 | 公式 | 含义 |
|------|------|------|
| ACOS | 花费 ÷ 销售额 × 100% | 广告成本占比，越低越好 |
| ROAS | 销售额 ÷ 花费 | 投入产出比，越高越好 |
| CTR | 点击数 ÷ 展示数 × 100% | 点击率，反映广告吸引力 |
| CVR | 订单数 ÷ 点击数 × 100% | 转化率，反映落地页质量 |
| CPC | 花费 ÷ 点击数 | 单次点击成本 |

## 优化建议解读

| 警告 | 含义 | 建议操作 |
|------|------|----------|
| 高 ACOS | 花费高但产出低 | 降低竞价、否定关键词或暂停 |
| 零展示 | 关键词没有获得曝光 | 提高竞价、放宽匹配类型 |
| 低 CTR | 广告吸引力不足 | 优化标题、图片、价格 |
| 预算浪费 | 高预算但转化差 | 降低日预算或检查投放设置 |

## 支持的广告类型

| 类型 | 缩写 | 说明 |
|------|------|------|
| Sponsored Products | SP | 商品推广（最常用） |
| Sponsored Brands | SB | 品牌推广 |
| Sponsored Display | SD | 展示型推广 |

## 注意事项

- API 调用有速率限制，默认每秒最多 1 次请求
- 报告生成可能需要几分钟，工具会自动等待
- 进程内缓存的数据在重启后会丢失
- 首次使用建议先用 `list` 命令测试连接是否正常

## 常见问题

**Q: 提示 401 Unauthorized？**
A: 检查 .env 中的凭证是否正确，Refresh Token 可能已过期，需要重新获取。

**Q: 提示 403 Forbidden？**
A: 确认你的卖家账号已开通 Advertising API 权限。

**Q: 报告为空？**
A: 检查广告活动是否有足够的历史数据（至少需要几天数据才有统计意义）。
