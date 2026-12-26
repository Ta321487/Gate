# 三链骨架体检：baseline 与 persistence 叠层是否对齐，并且各自能编译。
#
# 为什么需要：出包只编「本题挂上的岛」，没挂上的 Store 副本坏了永远不报。
# 这里不裁剪，直接把 baseline + 叠层合成一棵树编译，覆盖全部 Store。
#
# 检查项：
#   1) baseline 里用到 JDBC 入口的 Store，叠层必须有对应副本；
#   2) 叠层副本不得残留 JdbcSupport / JdbcTemplate import（TicketSql.db() 由本链 TicketSql 提供，允许）；
#   3) 叠层副本的 public static 方法签名必须覆盖 baseline（缺一个就可能「找不到符号」）；
#   4) baseline + 叠层合并后 mvn -o compile 通过（-SkipCompile 可跳过）。
#
# 用法：pwsh -File scripts\check-skeletons.ps1 [-SkipCompile]
param([switch]$SkipCompile)
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$baseRoot = Join-Path $root 'skeletons\baseline\backend'
$basePkg = Join-Path $baseRoot 'src\main\java\com\thesis'
$chains = @('persistence-mybatis', 'persistence-jpa')
$problems = New-Object System.Collections.Generic.List[string]

function Get-Sigs([string]$text) {
  $set = @{}
  foreach ($m in [regex]::Matches($text, '(?m)^[ \t]*public\s+static\s+(?:final\s+)?[\w.$]+(?:\s*<[^;{}()]*>)?(?:\s*\[\s*\])*\s+(\w+)\s*\(([^)]*)\)')) {
    $norm = ($m.Groups[2].Value -replace '\s+', ' ').Trim()
    if ($m.Groups[1].Value) { $set["$($m.Groups[1].Value)($norm)"] = $true }
  }
  return $set
}

$baseStores = @{}
foreach ($f in (Get-ChildItem $basePkg -Recurse -Filter *.java)) {
  $rel = $f.FullName.Substring($basePkg.Length).Trim('\')
  if ($rel -notmatch '^(capability|service)\\') { continue }
  $text = Get-Content -LiteralPath $f.FullName -Raw -Encoding utf8
  if ($text -notmatch 'JdbcSupport|JdbcTemplate|TicketSql\.db\(') { continue }
  $baseStores[$rel] = $text
}
"baseline 需转换的 Store：$($baseStores.Count)"

foreach ($chain in $chains) {
  $ovPkg = Join-Path $root "skeletons\overlays\$chain\backend\src\main\java\com\thesis"
  if (-not (Test-Path $ovPkg)) { $problems.Add("$chain 叠层缺失"); continue }
  $missing = 0; $residue = @(); $sigMiss = 0
  foreach ($rel in $baseStores.Keys) {
    $ovFile = Join-Path $ovPkg $rel
    if (-not (Test-Path $ovFile)) { $missing++; if ($missing -le 5) { $problems.Add("${chain}: 缺副本 $rel") }; continue }
    $ovText = Get-Content -LiteralPath $ovFile -Raw -Encoding utf8
    if ($ovText -match 'import com\.thesis\.config\.JdbcSupport|import org\.springframework\.jdbc\.core\.JdbcTemplate') {
      $residue += $rel
    }
    $need = Get-Sigs $baseStores[$rel]
    $have = Get-Sigs $ovText
    $lack = @($need.Keys | Where-Object { -not $have.ContainsKey($_) })
    if ($lack.Count -gt 0) {
      $sigMiss += $lack.Count
      if ($sigMiss -le 8) { $problems.Add("${chain}: $rel 缺方法 $($lack -join ' / ')") }
    }
  }
  if ($residue.Count -gt 0) { $problems.Add("${chain}: 残留 JDBC import $($residue -join ', ')") }
  "  $chain：缺副本 $missing · 缺方法 $sigMiss · JDBC 残留 $($residue.Count)"

  if ($SkipCompile) { continue }
  $dst = Join-Path $root "data\_skelet_$($chain -replace 'persistence-','')"
  if (Test-Path "$dst\backend") { Remove-Item "$dst\backend" -Recurse -Force -ErrorAction SilentlyContinue }
  New-Item -ItemType Directory -Force -Path $dst | Out-Null
  Copy-Item $baseRoot "$dst\backend" -Recurse -Force
  Copy-Item (Join-Path $root "skeletons\overlays\$chain\backend\pom.xml") "$dst\backend\pom.xml" -Force -ErrorAction SilentlyContinue
  Copy-Item (Join-Path $root "skeletons\overlays\$chain\backend\src\*") "$dst\backend\src\" -Recurse -Force
  Remove-Item "$dst\backend\src\main\java\com\thesis\config\JdbcSupport.java" -Force -ErrorAction SilentlyContinue
  Remove-Item "$dst\backend\src\main\java\com\thesis\config\MbBridge.java" -Force -ErrorAction SilentlyContinue
  Push-Location "$dst\backend"
  $log = & 'D:\apache-maven-3.8.6\bin\mvn.cmd' -o -q -B -DskipTests compile 2>&1
  $code = $LASTEXITCODE
  Pop-Location
  if ($code -ne 0) {
    $errs = @($log | Select-String -Pattern '^\[ERROR\].*\.java' | Select-Object -First 5)
    $problems.Add("$chain 全骨架编译失败 $($errs -join ' | ')")
  } else {
    "  $chain：全骨架编译通过"
  }
}

# jdbc 链就是 baseline 本身（无叠层）：也要能编，否则「三端都有」是假话
if (-not $SkipCompile) {
  $dst = Join-Path $root 'data\_skelet_jdbc'
  if (Test-Path "$dst\backend") { Remove-Item "$dst\backend" -Recurse -Force -ErrorAction SilentlyContinue }
  New-Item -ItemType Directory -Force -Path $dst | Out-Null
  Copy-Item $baseRoot "$dst\backend" -Recurse -Force
  Push-Location "$dst\backend"
  $log = & 'D:\apache-maven-3.8.6\bin\mvn.cmd' -o -q -B -DskipTests compile 2>&1
  $code = $LASTEXITCODE
  Pop-Location
  if ($code -ne 0) {
    $errs = @($log | Select-String -Pattern '^\[ERROR\].*\.java' | Select-Object -First 5)
    $problems.Add("persistence-jdbc（baseline）全骨架编译失败 $($errs -join ' | ')")
  } else {
    "  persistence-jdbc：全骨架编译通过（Store $($baseStores.Count) 个）"
  }
}

if ($problems.Count -eq 0) { "三链骨架对齐且可编译"; exit 0 }
"三链骨架有问题 $($problems.Count) 项："
$problems | ForEach-Object { "  $_" }
exit 1
