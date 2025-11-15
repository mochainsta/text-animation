#!/usr/bin/env python3
"""
ジェットカット編集スクリプト
無音部分を自動検出して削除し、音声がある部分だけを抽出
"""

import subprocess
import json
import os
import sys
from pathlib import Path

# 設定
INPUT_FILE = "/Users/kawakamitomokazu/Library/Mobile Documents/com~apple~CloudDocs/友和との共有ホルダー/【イノベートクロス】経理書類/支払い(請求書)/2025年/10月/sozai.mov"
OUTPUT_DIR = "/Users/kawakamitomokazu/Library/Mobile Documents/com~apple~CloudDocs/友和との共有ホルダー/【イノベートクロス】経理書類/支払い(請求書)/2025年/10月"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "sozai_jetcut_synced.mp4")
TEMP_DIR = "/tmp/jetcut_temp"

# ジェットカット設定
SILENCE_THRESHOLD = "-30dB"  # 無音判定の閾値
MIN_SILENCE_DURATION = 0.5   # 最小無音時間（秒）
MIN_SEGMENT_LENGTH = 0.5     # 最小セグメント長（秒）
SKIP_BEGINNING = 2.0         # 冒頭スキップ時間（秒）

def run_command(cmd, capture_output=True):
    """コマンドを実行"""
    print(f"実行中: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=capture_output, text=True)
    if result.returncode != 0 and capture_output:
        print(f"エラー: {result.stderr}")
    return result

def detect_silence(input_file):
    """ffmpegで無音部分を検出"""
    print(f"\n【ステップ1】無音検出中...")
    print(f"  閾値: {SILENCE_THRESHOLD}")
    print(f"  最小無音時間: {MIN_SILENCE_DURATION}秒")

    cmd = [
        "ffmpeg",
        "-i", input_file,
        "-af", f"silencedetect=noise={SILENCE_THRESHOLD}:d={MIN_SILENCE_DURATION}",
        "-f", "null",
        "-"
    ]

    result = run_command(cmd)
    return result.stderr

def parse_silence_intervals(silence_output):
    """無音区間をパース"""
    silence_starts = []
    silence_ends = []

    for line in silence_output.split('\n'):
        if 'silence_start' in line:
            try:
                start = float(line.split('silence_start: ')[1].split()[0])
                silence_starts.append(start)
            except (IndexError, ValueError):
                continue
        elif 'silence_end' in line:
            try:
                end = float(line.split('silence_end: ')[1].split()[0])
                silence_ends.append(end)
            except (IndexError, ValueError):
                continue

    # 無音区間のペアを作成
    silence_intervals = []
    for i in range(min(len(silence_starts), len(silence_ends))):
        silence_intervals.append((silence_starts[i], silence_ends[i]))

    return silence_intervals

def get_video_duration(input_file):
    """動画の長さを取得"""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        input_file
    ]

    result = run_command(cmd)
    data = json.loads(result.stdout)
    return float(data['format']['duration'])

def calculate_segments(silence_intervals, total_duration, skip_beginning):
    """音声がある部分のセグメントを計算"""
    segments = []

    # 開始位置（冒頭スキップを考慮）
    current_pos = skip_beginning

    for silence_start, silence_end in silence_intervals:
        # 無音開始前までがセグメント
        if silence_start > current_pos:
            segment_duration = silence_start - current_pos
            if segment_duration >= MIN_SEGMENT_LENGTH:
                segments.append((current_pos, silence_start))
        # 次の開始位置は無音終了後
        current_pos = silence_end

    # 最後のセグメント
    if current_pos < total_duration:
        segment_duration = total_duration - current_pos
        if segment_duration >= MIN_SEGMENT_LENGTH:
            segments.append((current_pos, total_duration))

    return segments

def extract_segments(input_file, segments, temp_dir):
    """セグメントを抽出"""
    print(f"\n【ステップ2】音声セグメントを抽出中...")

    os.makedirs(temp_dir, exist_ok=True)
    segment_files = []

    for i, (start, end) in enumerate(segments):
        segment_file = os.path.join(temp_dir, f"segment_{i:04d}.mp4")
        duration = end - start

        print(f"  セグメント {i+1}/{len(segments)}: {start:.2f}秒 - {end:.2f}秒 (長さ: {duration:.2f}秒)")

        cmd = [
            "ffmpeg",
            "-i", input_file,
            "-ss", str(start),
            "-t", str(duration),
            "-c:v", "libx264",
            "-c:a", "aac",
            "-y",
            segment_file
        ]

        run_command(cmd, capture_output=True)
        segment_files.append(segment_file)

    return segment_files

def concatenate_segments(segment_files, output_file, temp_dir):
    """セグメントを結合"""
    print(f"\n【ステップ3】セグメントを結合中...")

    # 結合リストファイルを作成
    concat_file = os.path.join(temp_dir, "concat_list.txt")
    with open(concat_file, 'w') as f:
        for segment_file in segment_files:
            f.write(f"file '{segment_file}'\n")

    cmd = [
        "ffmpeg",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-c", "copy",
        "-y",
        output_file
    ]

    run_command(cmd, capture_output=True)
    print(f"\n✅ 出力完了: {output_file}")

def cleanup_temp_files(temp_dir):
    """一時ファイルを削除"""
    import shutil
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
        print(f"\n🧹 一時ファイルを削除しました")

def main():
    print("=" * 60)
    print("🎬 ジェットカット編集ツール")
    print("=" * 60)
    print(f"\n入力ファイル: {INPUT_FILE}")
    print(f"出力ファイル: {OUTPUT_FILE}")
    print(f"\n設定:")
    print(f"  - 無音閾値: {SILENCE_THRESHOLD}")
    print(f"  - 最小無音時間: {MIN_SILENCE_DURATION}秒")
    print(f"  - 最小セグメント長: {MIN_SEGMENT_LENGTH}秒")
    print(f"  - 冒頭スキップ: {SKIP_BEGINNING}秒")

    # 入力ファイルの存在確認
    if not os.path.exists(INPUT_FILE):
        print(f"\n❌ エラー: 入力ファイルが見つかりません: {INPUT_FILE}")
        sys.exit(1)

    # 無音検出
    silence_output = detect_silence(INPUT_FILE)
    silence_intervals = parse_silence_intervals(silence_output)

    print(f"\n検出された無音区間: {len(silence_intervals)}個")
    for i, (start, end) in enumerate(silence_intervals[:5], 1):  # 最初の5個を表示
        print(f"  {i}. {start:.2f}秒 - {end:.2f}秒 (長さ: {end-start:.2f}秒)")
    if len(silence_intervals) > 5:
        print(f"  ... 他 {len(silence_intervals) - 5}個")

    # 動画の長さを取得
    total_duration = get_video_duration(INPUT_FILE)
    print(f"\n元の動画の長さ: {total_duration:.2f}秒")

    # セグメント計算
    segments = calculate_segments(silence_intervals, total_duration, SKIP_BEGINNING)
    print(f"\n抽出されるセグメント: {len(segments)}個")

    total_output_duration = sum(end - start for start, end in segments)
    print(f"出力動画の予想時間: {total_output_duration:.2f}秒")
    print(f"削減時間: {total_duration - total_output_duration:.2f}秒 ({(1 - total_output_duration/total_duration)*100:.1f}%削減)")

    # セグメント抽出
    segment_files = extract_segments(INPUT_FILE, segments, TEMP_DIR)

    # セグメント結合
    concatenate_segments(segment_files, OUTPUT_FILE, TEMP_DIR)

    # 一時ファイル削除
    cleanup_temp_files(TEMP_DIR)

    print("\n" + "=" * 60)
    print("🎉 ジェットカット編集完了！")
    print("=" * 60)
    print(f"\n📊 サマリー:")
    print(f"  元の長さ: {total_duration:.2f}秒")
    print(f"  編集後の長さ: {total_output_duration:.2f}秒")
    print(f"  削減時間: {total_duration - total_output_duration:.2f}秒")
    print(f"  削減率: {(1 - total_output_duration/total_duration)*100:.1f}%")
    print(f"  セグメント数: {len(segments)}個")
    print(f"\n出力: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
