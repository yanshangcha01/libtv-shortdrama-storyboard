#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
create_nodes.py — 把 nodes_manifest.json 批量建成 LibTV 画布节点

流程：
  1. 先建所有锚点(生图)节点 → 拿到真实 nodeKey
  2. 再建分镜(生视频)节点，用 --left 把锚点连到分镜（保证人物/场景一致性）
  3. ⚠️ 绝不调用 -r/--run，不触发生成；最后只打印节点清单交人类审阅。

用法：
  python3 scripts/create_nodes.py --project <画布UUID> --manifest nodes_manifest.json
  python3 scripts/create_nodes.py --project <UUID> --manifest x.json --dry-run
"""
import json
import re
import sys
import subprocess
import argparse


def run_libtv(cmd, dry_run):
    if dry_run:
        print("[DRY-RUN]", " ".join(cmd))
        return '{"newNodeKey":"dryrun"}'
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout


def extract_key(out):
    m = re.search(r'"(?:newNodeKey|nodeKey)":"([^"]+)"', out)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser(description="批量创建 LibTV 分镜节点")
    ap.add_argument("--project", required=True, help="目标画布 UUID")
    ap.add_argument("--manifest", required=True, help="nodes_manifest.json 路径")
    ap.add_argument("--dry-run", action="store_true", help="只打印命令不执行")
    args = ap.parse_args()

    try:
        m = json.load(open(args.manifest, encoding="utf-8"))
    except Exception as e:
        print("错误: 无法解析 manifest:", e, file=sys.stderr)
        sys.exit(2)

    suffix = m.get("visual_style_suffix", "9:16竖幅+电影级光影+写实风格+无字幕无水印")
    img_model = m.get("image_model", "Lib Image")
    vid_model = m.get("video_model", "Seedance 2.0 VIP")
    ratio = m.get("ratio", "9:16")

    anchor_map = {}          # 逻辑 id -> 真实 nodeKey
    report_anchors = []
    report_shots = []

    # ---- 1. 锚点节点（生图） ----
    for a in m.get("anchors", []):
        aid = a["id"]
        aname = a["name"]
        aprompt = a["prompt"]
        full = f"{aprompt} {suffix}"
        cmd = ["libtv", "node", "create", aname, "-p", args.project,
               "-t", "image", "--prompt", full,
               "-s", f"model={img_model}", "-s", f"ratio={ratio}"]
        out = run_libtv(cmd, args.dry_run)
        key = extract_key(out)
        if not key and not args.dry_run:
            print(f"错误: 创建锚点节点失败: {aname}", file=sys.stderr)
            print(out, file=sys.stderr)
            sys.exit(1)
        anchor_map[aid] = key
        report_anchors.append(f"  • [{aid}] {aname}  →  {key}")

    # ---- 2. 分镜节点（生视频，连锚点） ----
    for s in m.get("shots", []):
        sid = s["id"]
        sname = s["name"]
        sprompt = s["prompt"]
        dur = s.get("duration", 10)
        if isinstance(dur, str):
            dur = int(dur.rstrip("s"))
        refs = s.get("anchor_refs", [])

        # 防护：prompt 里提到但 anchor_refs 漏写的锚点，自动补连（避免建节点被拒）
        import re as _re
        mentioned = set(_re.findall(r'\{\{Node\s+([A-Za-z0-9_]+)\}\}', s["prompt"]))
        for m in mentioned:
            if m in anchor_map and m not in refs:
                refs.append(m)
                print(f"  注: 分镜 {sid} 的 prompt 引用了 {m}，但 anchor_refs 未列，已自动补连")

        # 把 prompt 中的 {{Node <逻辑id>}} 替换为真实 nodeKey
        for aid, realkey in anchor_map.items():
            sprompt = sprompt.replace(f"{{{{Node {aid}}}}}", f"{{{{Node {realkey}}}}}")

        full = f"{sprompt} {suffix}"

        left_args = []
        ref_list = []
        for ref in refs:
            rk = anchor_map.get(ref)
            if not rk:
                print(f"错误: 分镜 {sid} 引用了未知锚点: {ref}", file=sys.stderr)
                sys.exit(1)
            left_args += ["--left", rk]
            ref_list.append(ref)

        cmd = ["libtv", "node", "create", sname, "-p", args.project,
               "-t", "video", "--prompt", full,
               "-s", f"model={vid_model}", "-s", f"ratio={ratio}",
               "-s", f"duration={dur}", "-s", "modeType=image2video"] + left_args
        out = run_libtv(cmd, args.dry_run)
        key = extract_key(out)
        if not key and not args.dry_run:
            print(f"错误: 创建分镜节点失败: {sname}", file=sys.stderr)
            print(out, file=sys.stderr)
            sys.exit(1)
        report_shots.append(f"  • [分镜{sid}] {sname}  →  {key}   (引用: {' '.join(ref_list) or '无'})")

    # ---- 3. 输出清单（交人类审阅） ----
    print()
    print("=" * 50)
    print(" 节点创建完成 — 请去画布审阅，满意后手动点生成")
    print("=" * 50)
    print("锚点节点（生图）:")
    for r in report_anchors:
        print(r)
    print()
    print("分镜节点（生视频）:")
    for r in report_shots:
        print(r)
    print()
    print("⚠️  生成按钮由你控制，本脚本未触发生成（-r/--run 已禁用）。")
    print("=" * 50)


if __name__ == "__main__":
    main()
