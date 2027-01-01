import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "opportunities.json"
DEFAULT_OUTPUT = ROOT / "OPPORTUNITIES_AR.md"
REQUIRED_FIELDS = (
    "title",
    "organization",
    "description",
    "category",
    "source_url",
    "verified_at",
)


def validate_opportunity(item):
    if not isinstance(item, dict):
        return ["السجل ليس كائناً JSON"]

    errors = [
        f"الحقل مفقود: {field}"
        for field in REQUIRED_FIELDS
        if not isinstance(item.get(field), str) or not item[field].strip()
    ]
    if errors:
        return errors

    source_url = item["source_url"]
    try:
        parsed_url = urlparse(source_url)
        port = parsed_url.port
        valid_url = (
            parsed_url.scheme == "https"
            and parsed_url.hostname is not None
            and parsed_url.username is None
            and parsed_url.password is None
            and (port is None or port > 0)
        )
    except ValueError:
        valid_url = False
    if (
        not valid_url
        or any(character.isspace() for character in source_url)
        or any(character in source_url for character in "<>")
    ):
        errors.append("رابط المصدر يجب أن يكون HTTPS صالحاً")

    try:
        verified = date.fromisoformat(item["verified_at"])
        if verified.isoformat() != item["verified_at"]:
            raise ValueError
    except ValueError:
        errors.append("verified_at يجب أن يكون بصيغة YYYY-MM-DD")
    else:
        if verified > datetime.now(timezone.utc).date():
            errors.append("تاريخ التحقق لا يمكن أن يكون في المستقبل")

    return errors


def load_opportunities(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ملف البيانات يجب أن يحتوي كائناً JSON")
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("إصدار مخطط البيانات غير مدعوم")

    items = data.get("opportunities")
    if not isinstance(items, list):
        raise ValueError("opportunities يجب أن تكون قائمة")

    valid = []
    rejected = []
    for index, item in enumerate(items):
        errors = validate_opportunity(item)
        if errors:
            rejected.append((index, errors))
        else:
            valid.append(item)
    return valid, rejected


def _escape_markdown(value):
    value = " ".join(value.split())
    escapable = r"\`*_{}[]()#+-.!|>"
    return value.translate(str.maketrans({char: f"\\{char}" for char in escapable}))


def build_report(valid, rejected, generated_at=None):
    generated_at = generated_at or datetime.now(timezone.utc)
    generated_at = generated_at.astimezone(timezone.utc)
    timestamp = generated_at.strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# تقرير فرص الأعمال والدخل",
        "",
        f"**تاريخ التوليد:** {timestamp}",
        "",
        "> هذا التقرير معلوماتي. لا يضمن الدخل أو الأرباح.",
        "> لا تُعتبر الفرصة مؤكدة أو متاحة حالياً لمجرد وجود رابط لها.",
        "",
        "## الفرص التي اجتازت التحقق البنيوي",
        "",
    ]
    if not valid:
        lines.append("لا توجد فرص موثقة مستوفية للحقول المطلوبة حالياً.")
    else:
        for item in valid:
            lines.extend(
                [
                    f"### {_escape_markdown(item['title'])}",
                    f"- الجهة: {_escape_markdown(item['organization'])}",
                    f"- التصنيف: {_escape_markdown(item['category'])}",
                    f"- الوصف: {_escape_markdown(item['description'])}",
                    f"- تاريخ التحقق المسجل: {item['verified_at']}",
                    f"- المصدر: <{item['source_url']}>",
                    "",
                ]
            )
    lines.extend(
        [
            "",
            "## سجلات مستبعدة",
            "",
            f"عدد السجلات المستبعدة: {len(rejected)}",
            "",
            "## حدود التحقق",
            "",
            "- يجري التحقق من اكتمال الحقول وصيغة الرابط والتاريخ.",
            "- لا يجري هذا البرنامج فحصاً حياً للموقع أو تأكيداً لتوفر الفرصة.",
            "- يجب مراجعة المصدر الأصلي وشروطه قبل التواصل أو التقديم.",
            "- لا تُضاف بيانات افتراضية على أنها فرص حقيقية.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    valid, rejected = load_opportunities(args.data)
    report = build_report(valid, rejected)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"تم إنشاء التقرير: {args.output}")
    print(f"فرص مستوفية للحقول: {len(valid)}")
    print(f"سجلات مستبعدة: {len(rejected)}")


if __name__ == "__main__":
    main()
