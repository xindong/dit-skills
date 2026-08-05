#!/usr/bin/env python3
"""
飞书考勤查询与弹性工时统计脚本

用法:
    python3 attendance_query.py [月份]
    python3 attendance_query.py          # 默认本月
    python3 attendance_query.py last     # 上月
    python3 attendance_query.py 202605   # 指定月份(YYYYMM格式)
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from calendar import monthrange


def get_month_range(month_str=None):
    """获取月份的起止日期

    Args:
        month_str: 月份字符串，None=本月, "last"=上月, "YYYYMM"=指定月份

    Returns:
        (start_date, end_date, month_label) 元组
    """
    today = datetime.now()

    if month_str is None or month_str == "":
        # 本月
        year = today.year
        month = today.month
        label = f"{year}年{month}月"
    elif month_str.lower() == "last":
        # 上月
        first_day = today.replace(day=1)
        last_month = first_day - timedelta(days=1)
        year = last_month.year
        month = last_month.month
        label = f"{year}年{month}月"
    else:
        # 指定月份 YYYYMM
        try:
            year = int(month_str[:4])
            month = int(month_str[4:6])
            label = f"{year}年{month}月"
        except (ValueError, IndexError):
            print(f"❌ 月份格式错误: {month_str}，请使用 YYYYMM 格式（如 202605）")
            sys.exit(1)

    # 计算当月最后一天
    _, last_day = monthrange(year, month)
    start_date = int(f"{year}{month:02d}01")
    end_date = int(f"{year}{month:02d}{last_day}")

    return start_date, end_date, label


def query_attendance(start_date, end_date):
    """调用 lark-cli 查询考勤记录

    Args:
        start_date: 开始日期 (YYYYMMDD 整数)
        end_date: 结束日期 (YYYYMMDD 整数)

    Returns:
        考勤记录列表
    """
    cmd = [
        "lark-cli", "attendance", "user_tasks", "query",
        "--employee-type", "employee_no",
        "--data", json.dumps({
            "check_date_from": start_date,
            "check_date_to": end_date,
            "user_ids": []
        })
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            print(f"❌ 查询失败: {result.stderr}")
            sys.exit(1)

        data = json.loads(result.stdout)
        if not data.get("ok"):
            print(f"❌ API返回错误: {data}")
            sys.exit(1)

        return data["data"].get("user_task_results", [])
    except subprocess.TimeoutExpired:
        print("❌ 查询超时")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ 解析返回数据失败: {e}")
        sys.exit(1)


def parse_records(records):
    """解析考勤记录

    Args:
        records: 原始考勤记录列表

    Returns:
        解析后的记录列表，每个元素包含 day, weekday, check_in, check_out, status, actual_minutes
    """
    standard_minutes = 9 * 60  # 9小时弹性工作制

    parsed = []
    for record in records:
        day = record["day"]
        day_str = str(day)
        date_obj = datetime.strptime(day_str, "%Y%m%d")
        weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][date_obj.weekday()]

        # 获取第一条记录（正常班段）
        rec = record["records"][0] if record["records"] else {}

        check_in_result = rec.get("check_in_result", "")
        check_out_result = rec.get("check_out_result", "")

        # 判断是否为休息日
        if check_in_result == "NoNeedCheck" and check_out_result == "NoNeedCheck":
            parsed.append({
                "day": day,
                "day_label": f"{date_obj.month}月{date_obj.day}日",
                "weekday": weekday,
                "check_in": None,
                "check_out": None,
                "status": "rest",
                "actual_minutes": 0,
                "diff_minutes": 0,
            })
            continue

        # 获取打卡时间
        check_in_time = None
        check_out_time = None

        if "check_in_record" in rec and rec["check_in_record"]:
            ts = int(rec["check_in_record"].get("check_time", 0))
            if ts > 0:
                check_in_time = datetime.fromtimestamp(ts)

        if "check_out_record" in rec and rec["check_out_record"]:
            ts = int(rec["check_out_record"].get("check_time", 0))
            if ts > 0:
                check_out_time = datetime.fromtimestamp(ts)

        # 计算实际工时
        actual_minutes = 0
        diff_minutes = 0
        status = "normal"

        if check_in_time and check_out_time:
            actual_minutes = (check_out_time - check_in_time).total_seconds() / 60
            diff_minutes = actual_minutes - standard_minutes
            status = "recorded"
        elif check_in_result == "Normal" and check_out_result == "Normal":
            # 系统判定正常但无详细打卡记录
            actual_minutes = standard_minutes
            diff_minutes = 0
            status = "normal_no_record"
        elif check_in_result == "Todo" or check_out_result == "Todo":
            status = "todo"

        parsed.append({
            "day": day,
            "day_label": f"{date_obj.month}月{date_obj.day}日",
            "weekday": weekday,
            "check_in": check_in_time,
            "check_out": check_out_time,
            "status": status,
            "actual_minutes": actual_minutes,
            "diff_minutes": diff_minutes,
        })

    # 按日期排序
    parsed.sort(key=lambda x: x["day"])

    # 过滤掉未来日期（未打卡但日期在今天之后）
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    filtered = []
    for r in parsed:
        day_str = str(r["day"])
        date_obj = datetime.strptime(day_str, "%Y%m%d")
        if date_obj > today and r["status"] == "todo":
            # 未来日期且未打卡，跳过
            continue
        filtered.append(r)

    return filtered


def format_time(dt):
    """格式化时间"""
    if dt is None:
        return "-"
    return dt.strftime("%H:%M")


def format_minutes(minutes):
    """格式化分钟数为 XhYm"""
    if minutes == 0:
        return "0m"
    h = int(minutes // 60)
    m = int(abs(minutes) % 60)
    if h > 0:
        return f"{h}h{m:02d}m"
    return f"{m}m"


def print_report(records, month_label):
    """打印考勤报告

    Args:
        records: 解析后的考勤记录列表
        month_label: 月份标签
    """
    # 统计
    work_days = 0
    rest_days = 0
    extra_days = 0
    lack_days = 0
    normal_days = 0
    todo_days = 0

    total_standard = 0
    total_actual = 0
    total_extra = 0
    total_lack = 0

    standard_minutes = 9 * 60

    for r in records:
        if r["status"] == "rest":
            rest_days += 1
            continue

        work_days += 1
        total_standard += standard_minutes
        total_actual += r["actual_minutes"]

        if r["status"] == "todo":
            todo_days += 1
        elif r["diff_minutes"] > 0:
            extra_days += 1
            total_extra += r["diff_minutes"]
        elif r["diff_minutes"] < 0:
            lack_days += 1
            total_lack += -r["diff_minutes"]
        else:
            normal_days += 1

    total_diff = total_actual - total_standard

    # 打印报告
    print("=" * 65)
    print(f"📊 {month_label} 弹性出勤报告（9小时工作制）")
    print("=" * 65)

    print(f"\n📈 月度汇总")
    print(f"  工作日: {work_days} 天 | 休息日: {rest_days} 天")
    print(f"  标准总工时: {total_standard/60:.1f} 小时")
    print(f"  实际总工时: {total_actual/60:.1f} 小时")
    print(f"  净差值: {'+' if total_diff >= 0 else ''}{total_diff:.0f} 分钟 ({'+' if total_diff >= 0 else ''}{total_diff/60:.1f} 小时)")

    print(f"\n📋 分布统计")
    print(f"  工时充足（含超出）: {extra_days + normal_days} 天")
    print(f"  工时不足: {lack_days} 天")
    print(f"  未打卡: {todo_days} 天")
    print(f"  累计多出: {total_extra:.0f} 分钟 ({total_extra/60:.1f} 小时)")
    print(f"  累计缺少: {total_lack:.0f} 分钟 ({total_lack/60:.1f} 小时)")

    if total_diff > 0:
        print(f"\n✅ 结论: 整体出勤正常，累计多出 {total_diff:.0f} 分钟（约 {total_diff/60:.1f} 小时）")
    elif total_diff < 0:
        print(f"\n⚠️  结论: 累计缺少 {-total_diff:.0f} 分钟（约 {-total_diff/60:.1f} 小时）")
    else:
        print(f"\n✅ 结论: 出勤时间刚好正常")

    # 详细记录
    print(f"\n{'=' * 65}")
    print(f"{'日期':<10} {'星期':<6} {'到岗':<8} {'离岗':<8} {'实际工时':<10} {'弹性结果'}")
    print("-" * 65)

    for r in records:
        if r["status"] == "rest":
            print(f"{r['day_label']:<10} {r['weekday']:<6} {'-':<8} {'-':<8} {'休息日':<10} 🔵 休息")
        elif r["status"] == "todo":
            print(f"{r['day_label']:<10} {r['weekday']:<6} {'-':<8} {'-':<8} {'-':<10} ⚪ 未打卡")
        elif r["status"] == "normal_no_record":
            print(f"{r['day_label']:<10} {r['weekday']:<6} {'-':<8} {'-':<8} {'正常出勤':<10} ✅ 正常")
        else:
            diff = r["diff_minutes"]
            if diff > 0:
                status = f"✅ 多出 {diff:.0f} 分钟"
            elif diff < 0:
                status = f"⚠️  缺少 {-diff:.0f} 分钟"
            else:
                status = "✅ 刚好正常"

            print(f"{r['day_label']:<10} {r['weekday']:<6} {format_time(r['check_in']):<8} "
                  f"{format_time(r['check_out']):<8} {format_minutes(r['actual_minutes']):<10} {status}")

    print("=" * 65)


def main():
    # 解析参数
    month_arg = sys.argv[1] if len(sys.argv) > 1 else None

    # 获取月份范围
    start_date, end_date, month_label = get_month_range(month_arg)

    print(f"🔍 正在查询 {month_label} 的考勤记录...\n")

    # 查询考勤
    raw_records = query_attendance(start_date, end_date)

    if not raw_records:
        print(f"ℹ️  {month_label} 暂无考勤记录")
        return

    # 解析记录
    parsed_records = parse_records(raw_records)

    # 打印报告
    print_report(parsed_records, month_label)


if __name__ == "__main__":
    main()
