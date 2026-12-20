---
description: 当面学生包热修落地（禁整文件盖骨架；手术补丁 + 无 BOM + compile）
alwaysApply: true
---

# 当面学生包热修落地（擦包验）

细则真源：[`docs/student-pack-hotfix-land.md`](../../docs/student-pack-hotfix-land.md)（**必读避错全表**）。  
默认仍 **修工厂**；落地只验当班包，不是真源。

## 硬停（触即停）

1. 学生包根路径未枚举验证（凭记忆中文路径开写）。  
2. 与工厂对口文件行数量级差一截仍要整文件覆盖。  
3. 从 `skeletons/**` 直接 `copy` 进已 remap 包。  
4. 全文 `com.thesis`→包名冒充适配。  
5. 持久化世代未核（jdbc/mybatis/jpa）就盖错一代。  
6. PowerShell 默认 UTF-8 写 `.java`（易带 BOM）且无剥 BOM 验收。  
7. 只改 Store/Controller/前端之一却宣称闭环已齐。  
8. 未 `mvn -DskipTests compile` 绿就要报落地完成。  
9. 编红后只剥 BOM、不还原错盖文件。  
10. 锚点替换未命中仍报已打补丁。

## DO

1. 底稿=学生包当前文件；只抽工厂**语义片段**；包名/import/同包依赖跟学生包。  
2. 每文件过身份卡：真实路径、package、import、世代、体积、已有符号、回滚点。  
3. 补丁用 Python 等 **UTF-8 无 BOM**；ACL 紧则临时文件再改名（仍禁止改回整文件覆盖）。  
4. 收工：标记在 + 无 `\ufeff` + compile 绿 + 列出学生包内相对路径。

## DON'T

- 整文件盖骨架；替换包名冒充适配；落地代替工厂修复。  
- 内联脚本撕烂中文路径就改写工厂目录冒充。  
- 把工厂 LLM/Key/工厂腔文案拷进包；另起平行类/开关。  
- 「已写入」或「工厂测绿」冒充「学生包 compile 绿」。
