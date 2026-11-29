#!/bin/bash
# 双击运行：默认执行演练（Dry-run）；交互终端且已配置远程与提交时可输入 PUBLISH 确认真实发布
cd "$(dirname "$0")" || exit 1
if [[ $# -gt 0 ]]; then
  bash scripts/publish.sh "$@"
else
  bash scripts/publish.sh --dry-run
fi
rc=$?
echo
if [ $rc -eq 0 ]; then
  echo "✓ 演练完成。"
  if [[ $# -eq 0 && -t 0 ]] && git remote get-url origin >/dev/null 2>&1 && git rev-parse --verify HEAD >/dev/null 2>&1; then
    read -r -p "检测到远程 origin 且仓库已有提交。若要真实发布到 gh-pages，请输入 PUBLISH（直接回车跳过）：" ans
    if [[ "$ans" == "PUBLISH" ]]; then
      bash scripts/publish.sh --publish
      rc=$?
    else
      echo "已跳过发布。"
    fi
  fi
else
  echo "✗ 失败（exit $rc），请查看上面的日志。"
fi
if [[ -t 0 ]]; then
  read -r -p "按回车关闭窗口…" _
fi
exit $rc
