# 同步 mybatis 叠层里「机械移植」类文件：以 baseline 为准重新生成。
#
# 分工（勿混）：
#   config/*、mapper/*、resources/mapper/*：手写基础设施，不在此脚本内。
#   含 MybatisSupport.mapper( 的文件：手工 Mapper 化版，脚本不覆盖（语义要对齐见测试）。
#   其余：按下面机械规则从 baseline 生成，基线改了重跑即可，别再手改副本。
#
# 用法：pwsh -File scripts\sync-mybatis-overlay.ps1 [-Check]
#   -Check 只对比不落盘，有差异时退出码 1（CI/测试用）
param([switch]$Check)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$baseRoot = Join-Path $root 'skeletons\baseline\backend\src\main\java\com\thesis'
$ovRoot = Join-Path $root 'skeletons\overlays\persistence-mybatis\backend\src\main\java\com\thesis'
# 第三方/框架 import 也走 com.thesis 的替代品
$map = [ordered]@{
  'import com.thesis.config.JdbcSupport;'                     = 'import com.thesis.config.MybatisSupport;'
  'import org.springframework.jdbc.core.JdbcTemplate;'        = 'import com.thesis.config.MbSql;'
  'import org.springframework.jdbc.support.GeneratedKeyHolder;' = 'import com.thesis.config.GeneratedKeyHolder;'
  'import org.springframework.jdbc.support.KeyHolder;'        = 'import com.thesis.config.KeyHolder;'
  'JdbcSupport.jdbc()'                                        = 'MybatisSupport.db()'
  'JdbcTemplate'                                              = 'MbSql'
  'TicketSql.db()'                                            = 'MybatisSupport.db()'
}

function Convert-ToMybatis([string]$text) {
  foreach ($k in $map.Keys) { $text = $text.Replace($k, $map[$k]) }
  # 包内绝对路径归一：TicketSql.db() 的限定前缀会被替换成错误子包（如 com.thesis.capability.MybatisSupport），
  # 出包时包名 remap 后就指向不存在的类。统一收回到基础设施所在包 com.thesis.config。
  $text = [regex]::Replace($text, 'com\.thesis\.\w+\.(MybatisSupport|MbSql)', 'com.thesis.config.$1')
  # 用到 MybatisSupport 但没 import 的，补在 package 行之后（包名 remap 前仍是 com.thesis）
  if ($text -match 'MybatisSupport\.' -and
      $text -notmatch 'import\s+com\.thesis\.config\.MybatisSupport;') {
    $text = [regex]::Replace(
      $text,
      '(?m)^(package\s+[\w.]+;\s*\r?\n)',
      "`$1`nimport com.thesis.config.MybatisSupport;`n",
      1
    )
  }
  return $text
}

$diffs = @()
$written = 0
$baseFiles = Get-ChildItem -Recurse -File $baseRoot -Filter *.java
foreach ($f in $baseFiles) {
  $rel = $f.FullName.Substring($baseRoot.Length).TrimStart('\')
  if ($rel -like 'config\*' -or $rel -like 'mapper\*') { continue }
  $raw = Get-Content -LiteralPath $f.FullName -Raw -Encoding utf8
  if ($raw -notmatch 'JdbcSupport|JdbcTemplate|MbBridge|TicketSql\.db\(\)') { continue }
  $dst = Join-Path $ovRoot $rel
  $want = Convert-ToMybatis $raw
  if (Test-Path $dst) {
    $cur = Get-Content -LiteralPath $dst -Raw -Encoding utf8
    if ($cur -match 'MybatisSupport\.mapper\(') { continue }   # 手工 Mapper 化，跳过
    if ($cur -eq $want) { continue }
  }
  $diffs += $rel
  if (-not $Check) {
    $dir = Split-Path -Parent $dst
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    Set-Content -LiteralPath $dst -Value $want -Encoding utf8 -NoNewline
    $written++
  }
}
if ($Check) {
  if ($diffs.Count -gt 0) {
    "叠层与 baseline 不一致 $($diffs.Count) 个："
    $diffs | ForEach-Object { "  $_" }
    exit 1
  }
  "叠层与 baseline 一致"
  exit 0
}
"同步 $written 个（差异 $($diffs.Count)）"
