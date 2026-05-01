# 企业级AI智能知识库问答系统

## 项目概述

本系统是一个基于Java与Python双语言架构的企业级AI智能知识库问答系统，采用RAG（检索增强生成）技术，旨在解决企业内部文档分散、查询效率低下以及通用大模型存在的"幻觉"与数据泄露风险。

## 系统架构

### 双语言架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                        前端/客户端层                              │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Java后端服务 (Spring Boot)                     │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌──────────┐ │
│  │  控制器层    │ │  业务逻辑层  │ │  权限控制    │ │ 数据访问 │ │
│  │  (REST API) │ │  (Service)  │ │  (Security) │ │  (JPA)   │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └──────────┘ │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Python RAG服务 (Flask)                        │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌──────────┐ │
│  │ 文档解析    │ │ 文本分块    │ │ 向量化      │ │ 混合检索 │ │
│  │  (Parser)  │ │  (Chunker)  │ │ (Vectorizer)│ │ (Hybrid) │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └──────────┘ │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    RAG生成器 (LLM)                           ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                         数据存储层                                │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────────┐  │
│  │   MySQL     │ │   FAISS     │ │     Elasticsearch       │  │
│  │  (关系数据)  │ │  (向量索引)  │ │     (关键词检索)        │  │
│  └─────────────┘ └─────────────┘ └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 技术栈

#### Java后端
- **框架**: Spring Boot 3.2.0
- **安全**: Spring Security + JWT
- **数据访问**: Spring Data JPA
- **数据库**: MySQL
- **通信**: OkHttp3 (调用Python服务)
- **工具**: Lombok, Jackson

#### Python服务
- **框架**: Flask 3.0
- **文档解析**: PyPDF, python-docx, openpyxl, python-pptx
- **文本处理**: LangChain, tiktoken
- **向量化**: Sentence-Transformers
- **向量存储**: FAISS
- **关键词检索**: Elasticsearch
- **LLM集成**: OpenAI API

## 核心功能

### 1. 文档管理
- 支持多种文档格式：PDF、DOCX、TXT、Markdown、PPTX、XLSX
- 文档上传与存储
- 文档元数据管理（标题、描述、部门、安全级别）
- 文档处理状态追踪

### 2. RAG流程
- **文档解析**: 自动提取各种格式文档的文本内容
- **智能分块**: 基于句子和token数量的语义分块，支持重叠
- **向量化**: 使用Sentence-Transformers生成文本向量
- **混合检索**: 
  - 向量相似度检索 (FAISS)
  - 关键词检索 (Elasticsearch)
  - 分数融合与重排序
- **答案生成**: 基于检索上下文的LLM生成

### 3. 权限控制
- 基于角色的访问控制 (RBAC)
- 部门级别权限隔离
- JWT令牌认证
- 文档级访问控制

### 4. 对话管理
- 多轮对话支持
- 对话历史记录
- 消息溯源（关联检索到的文档片段）

## 项目结构

```
5101/
├── java-backend/                    # Java后端服务
│   ├── src/main/
│   │   ├── java/com/enterprise/ai/
│   │   │   ├── config/             # 配置类
│   │   │   ├── controller/         # REST控制器
│   │   │   ├── dto/                # 数据传输对象
│   │   │   ├── entity/             # JPA实体
│   │   │   ├── exception/          # 异常处理
│   │   │   ├── repository/         # 数据访问层
│   │   │   ├── security/           # 安全配置
│   │   │   └── service/            # 业务逻辑层
│   │   └── resources/
│   │       └── application.yml     # 应用配置
│   └── pom.xml                     # Maven依赖
│
├── python-service/                  # Python RAG服务
│   ├── utils/
│   │   ├── document_parser.py      # 文档解析器
│   │   ├── text_chunker.py         # 文本分块器
│   │   ├── vectorizer.py           # 向量化器
│   │   ├── hybrid_retriever.py     # 混合检索器
│   │   ├── rag_generator.py        # RAG生成器
│   │   └── document_processor.py   # 文档处理器
│   ├── app.py                      # Flask应用入口
│   ├── config.py                   # 配置管理
│   ├── .env                        # 环境变量
│   └── requirements.txt            # Python依赖
│
├── sql/
│   └── init_database.sql           # 数据库初始化脚本
│
├── start-all.bat                    # 一键启动脚本
├── start-java.bat                   # Java服务启动脚本
├── start-python.bat                 # Python服务启动脚本
└── README.md
```

## 快速开始

### 环境要求

#### Java后端
- JDK 17+
- Maven 3.8+
- MySQL 8.0+

#### Python服务
- Python 3.9+
- pip
- （可选）Elasticsearch 8.x

### 安装步骤

#### 1. 数据库初始化

```bash
# 执行SQL脚本初始化数据库
mysql -u root -p < sql/init_database.sql
```

#### 2. 配置Java后端

编辑 `java-backend/src/main/resources/application.yml`：

```yaml
spring:
  datasource:
    url: jdbc:mysql://localhost:3306/knowledge_base
    username: root
    password: your_mysql_password

python:
  service:
    url: http://localhost:5000

jwt:
  secret: your_jwt_secret_key_here_must_be_at_least_256_bits_long
```

#### 3. 配置Python服务

编辑 `python-service/.env`：

```env
OPENAI_API_KEY=your_openai_api_key_here
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHUNK_SIZE=512
CHUNK_OVERLAP=50
```

### 启动服务

#### 方式一：使用启动脚本（Windows）

```cmd
# 启动所有服务
start-all.bat

# 或单独启动
start-java.bat
start-python.bat
```

#### 方式二：手动启动

**启动Java后端：**
```bash
cd java-backend
mvn clean compile
mvn spring-boot:run
```

**启动Python服务：**
```bash
cd python-service

# 创建虚拟环境（可选）
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py
```

## API接口

### Java后端接口 (端口: 8080)

#### 认证接口

**用户注册**
```
POST /api/v1/auth/register
Content-Type: application/json

{
  "username": "user1",
  "password": "password123",
  "email": "user1@example.com",
  "department": "技术部"
}
```

**用户登录**
```
POST /api/v1/auth/login
Content-Type: application/json

{
  "username": "user1",
  "password": "password123"
}

Response:
{
  "token": "jwt_token_here",
  "userId": 1,
  "username": "user1",
  "email": "user1@example.com",
  "department": "技术部",
  "roles": ["ROLE_USER"]
}
```

**获取当前用户**
```
GET /api/v1/auth/me
Authorization: Bearer <jwt_token>
```

#### 文档接口

**上传文档**
```
POST /api/v1/documents/upload
Authorization: Bearer <jwt_token>
Content-Type: multipart/form-data

Parameters:
- file: 文件
- title: 文档标题（可选）
- description: 描述（可选）
- department: 部门
- securityLevel: 安全级别（默认: INTERNAL）
```

**处理文档**
```
POST /api/v1/documents/{documentId}/process
Authorization: Bearer <jwt_token>
```

**获取我的文档**
```
GET /api/v1/documents
Authorization: Bearer <jwt_token>
```

**获取部门文档**
```
GET /api/v1/documents/department
Authorization: Bearer <jwt_token>
```

**获取文档详情**
```
GET /api/v1/documents/{documentId}
Authorization: Bearer <jwt_token>
```

**获取文档分块**
```
GET /api/v1/documents/{documentId}/chunks
Authorization: Bearer <jwt_token>
```

**删除文档**
```
DELETE /api/v1/documents/{documentId}
Authorization: Bearer <jwt_token>
```

#### 对话接口

**创建对话**
```
POST /api/v1/conversations
Authorization: Bearer <jwt_token>
Parameters: title（可选）
```

**获取我的对话**
```
GET /api/v1/conversations
Authorization: Bearer <jwt_token>
```

**获取对话消息**
```
GET /api/v1/conversations/{conversationId}/messages
Authorization: Bearer <jwt_token>
```

**发送消息（RAG问答）**
```
POST /api/v1/conversations/{conversationId}/messages
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "content": "请解释一下公司的请假政策？"
}
```

**删除对话**
```
DELETE /api/v1/conversations/{conversationId}
Authorization: Bearer <jwt_token>
```

### Python服务接口 (端口: 5000)

#### 健康检查
```
GET /health
```

#### 文档处理
```
POST /api/v1/document/process
Content-Type: multipart/form-data 或 application/json

Parameters:
- file_path: 文件路径
- document_id: 文档ID
- file_type: 文件类型
```

#### 检索接口
```
POST /api/v1/retrieve
Content-Type: application/json

{
  "query": "搜索关键词",
  "document_ids": [1, 2, 3],  // 可选，限制文档范围
  "top_k": 5  // 可选，返回数量
}
```

#### 生成接口
```
POST /api/v1/generate
Content-Type: application/json

{
  "query": "用户问题",
  "contexts": [
    {
      "content": "参考内容",
      "document_title": "文档标题",
      "chunk_index": 0,
      "score": 0.85
    }
  ],
  "conversation_history": [
    {"role": "user", "content": "历史问题"},
    {"role": "assistant", "content": "历史回答"}
  ]
}
```

#### 完整RAG流程
```
POST /api/v1/rag/query
Content-Type: application/json

{
  "query": "用户问题",
  "document_ids": [1, 2],  // 可选
  "top_k": 5,
  "conversation_history": []  // 可选
}
```

## 数据模型

### 核心实体

#### User (用户)
- `id`: 主键
- `username`: 用户名（唯一）
- `password`: 密码（加密存储）
- `email`: 邮箱（唯一）
- `department`: 部门
- `roles`: 角色集合
- `accessibleDocuments`: 可访问文档集合

#### Role (角色)
- `id`: 主键
- `name`: 角色名（ROLE_USER, ROLE_ADMIN, ROLE_DEPT_ADMIN）
- `description`: 描述

#### Document (文档)
- `id`: 主键
- `title`: 标题
- `description`: 描述
- `fileName`: 原始文件名
- `filePath`: 存储路径
- `fileType`: 文件类型
- `fileSize`: 文件大小
- `department`: 所属部门
- `securityLevel`: 安全级别
- `status`: 状态（UPLOADED, PROCESSING, PROCESSED, FAILED）
- `uploadedBy`: 上传用户

#### DocumentChunk (文档分块)
- `id`: 主键
- `document`: 关联文档
- `chunkIndex`: 分块索引
- `content`: 分块内容
- `vectorId`: 向量ID
- `tokenCount`: Token数量

#### Conversation (对话)
- `id`: 主键
- `user`: 所属用户
- `title`: 对话标题
- `messages`: 消息列表

#### Message (消息)
- `id`: 主键
- `conversation`: 关联对话
- `role`: 角色（user/assistant）
- `content`: 内容
- `retrievedChunks`: 检索到的文档块
- `model`: 使用的模型
- `totalTokens`: 消耗Token数

## RAG工作流程

### 文档处理流程

```
1. 用户上传文档
   ↓
2. Java后端保存文件元数据到MySQL
   ↓
3. 调用Python服务处理文档
   ↓
4. Python解析器提取文本内容
   ↓
5. 文本分块器进行智能分块
   ↓
6. 向量化器生成向量
   ↓
7. 存储向量到FAISS，文本到Elasticsearch
   ↓
8. 返回分块结果给Java后端
   ↓
9. Java保存分块元数据到MySQL
```

### 问答流程

```
1. 用户提出问题
   ↓
2. Java后端接收请求，验证权限
   ↓
3. 调用Python检索服务
   ↓
4. 混合检索（向量+关键词）
   ↓
5. 分数融合与重排序
   ↓
6. 返回相关文档块
   ↓
7. 构建提示词（系统提示+上下文+问题）
   ↓
8. 调用LLM生成回答
   ↓
9. 返回回答及引用来源
   ↓
10. Java保存对话记录到MySQL
```

## 安全机制

### 认证与授权

1. **JWT认证**: 无状态Token认证，支持过期时间
2. **角色权限**: 
   - `ROLE_USER`: 普通用户，可上传文档、进行问答
   - `ROLE_ADMIN`: 管理员，可管理用户、所有文档
   - `ROLE_DEPT_ADMIN`: 部门管理员，可管理本部门文档

### 数据隔离

1. **部门隔离**: 用户只能访问本部门的文档
2. **文档级别控制**: 支持细粒度的文档访问权限
3. **安全级别**: 文档可设置安全级别（INTERNAL, CONFIDENTIAL, SECRET）

### 防止"幻觉"

1. **严格的系统提示**: 要求LLM只使用提供的上下文
2. **无上下文时拒绝回答**: 当没有相关文档时，明确说明无法回答
3. **来源引用**: 回答中包含引用的文档来源，便于追溯和验证

### 数据安全

1. **密码加密**: 使用BCrypt加密存储
2. **API密钥管理**: 通过环境变量配置，不提交到代码库
3. **CORS配置**: 支持跨域访问控制

## 配置说明

### Java后端配置 (application.yml)

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `server.port` | 服务端口 | 8080 |
| `spring.datasource.url` | 数据库连接 | - |
| `python.service.url` | Python服务地址 | http://localhost:5000 |
| `python.service.timeout` | 调用超时 | 60000ms |
| `jwt.secret` | JWT密钥 | - |
| `jwt.expiration` | Token过期时间 | 86400000ms (1天) |
| `file.storage.path` | 文件存储路径 | ./uploads |
| `file.storage.allowed-types` | 允许的文件类型 | pdf,docx,txt,md,pptx,xlsx |

### Python服务配置 (.env)

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `OPENAI_API_KEY` | OpenAI API密钥 | - |
| `OPENAI_MODEL` | 使用的模型 | gpt-3.5-turbo-1106 |
| `EMBEDDING_MODEL` | 向量化模型 | all-MiniLM-L6-v2 |
| `EMBEDDING_DIMENSION` | 向量维度 | 384 |
| `CHUNK_SIZE` | 分块大小（Token） | 512 |
| `CHUNK_OVERLAP` | 分块重叠（Token） | 50 |
| `MAX_RETRIEVAL_RESULTS` | 最大检索结果数 | 5 |
| `MIN_SCORE_THRESHOLD` | 最小相关度阈值 | 0.5 |

## 扩展与优化

### 性能优化

1. **向量索引优化**: 可使用FAISS的IVF、HNSW等索引类型提升检索速度
2. **批量处理**: 文档处理支持批量操作
3. **缓存机制**: 可添加Redis缓存热门查询结果
4. **异步处理**: 文档处理可改为异步队列（如RabbitMQ）

### 功能扩展

1. **多模型支持**: 可扩展支持多种LLM（Claude、文心一言等）
2. **文档版本管理**: 支持文档版本控制
3. **用户反馈**: 支持对回答的点赞/点踩，用于模型微调
4. **数据分析**: 记录用户查询行为，用于知识库优化
5. **OCR支持**: 支持图片型PDF的OCR识别

### 部署建议

1. **容器化**: 使用Docker Compose编排所有服务
2. **负载均衡**: 高并发场景下可部署多个Python服务实例
3. **数据库集群**: MySQL主从复制，Elasticsearch集群
4. **监控告警**: 集成Prometheus + Grafana进行监控

## 常见问题

### Q1: 支持哪些文档格式？
A: 当前支持PDF、DOCX、TXT、Markdown、PPTX、XLSX格式。可通过扩展`DocumentParser`添加更多格式支持。

### Q2: 如何处理大文档？
A: 系统采用智能分块策略，将大文档分割为适当大小的块（默认512 Token），块之间有重叠（默认50 Token）以保留上下文连续性。

### Q3: 向量检索和关键词检索如何结合？
A: 采用混合检索策略：
- 向量检索：捕捉语义相似度
- 关键词检索：捕捉精确匹配
- 分数融合：对两种检索结果进行归一化后加权融合（向量权重0.7，关键词权重0.3）

### Q4: 如何确保数据安全？
A: 从多个层面保障安全：
- 认证层：JWT无状态认证
- 授权层：基于角色和部门的权限控制
- 数据层：密码加密、敏感信息通过环境变量配置
- 业务层：严格的RAG提示词防止数据泄露

### Q5: 系统如何防止"幻觉"？
A: 通过多种机制：
- 系统提示词明确要求只使用提供的上下文
- 无相关上下文时明确拒绝回答
- 回答必须包含引用来源，便于追溯验证
- 可配置最低相关度阈值，过滤不相关内容

## 许可证

详见 [LICENSE](LICENSE) 文件。

---

**注意**: 本系统为企业级应用框架，生产环境部署前请确保：
1. 所有配置项已正确设置
2. 敏感信息（API密钥、数据库密码）已妥善管理
3. 已进行充分的安全审计
4. 根据实际业务需求调整相关参数
