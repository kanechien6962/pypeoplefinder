import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
import requests

from config import CONTACTS_ENC

try:
    import win32timezone
except ImportError:
    pass

try:
    from requests_negotiate_sspi import HttpNegotiateAuth
    HAS_SSPI = True
except ImportError:
    HAS_SSPI = False

REPORT_URL = "http://rep3/ReportServer?/Z99-Emp/EmpDoorRecQuery&rs:Format=CSV"
CACHE_FILE: Path = CONTACTS_ENC.parent / "today_record_cache.json"


class TimeRecord:
    @staticmethod
    def _today_str() -> str:
        return datetime.now().strftime("%Y/%m/%d")

    @staticmethod
    def _load_valid_today_cache() -> dict | None:
        """僅當快取存在、日期為今天且為成功資料時才回傳；過期或昨日資料皆視為無效。"""
        if not CACHE_FILE.exists():
            return None
        try:
            data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return None
            if data.get("date") != TimeRecord._today_str():
                return None
            if not data.get("ok"):
                return None
            return {
                "ok": True,
                "latest_time": data["latest_time"],
                "plus_9_time": data["plus_9_time"],
            }
        except Exception as e:
            print("load cache error:", repr(e))
            return None

    @staticmethod
    def _save_today_cache(record: dict) -> None:
        if not record.get("ok"):
            return
        try:
            CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "date": TimeRecord._today_str(),
                "latest_time": record["latest_time"],
                "plus_9_time": record["plus_9_time"],
                "ok": True,
            }
            CACHE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            print("save cache error:", repr(e))

    @staticmethod
    def fetch_today_record(force: bool = False) -> dict:
        """優先使用當日已查詢的快取資料；若非今日資料或 force=True 則重新查詢並存檔。"""
        if not force:
            cached = TimeRecord._load_valid_today_cache()
            if cached is not None:
                return cached

        try:
            today = TimeRecord._today_str()

            params = {
                "rs:Format": "CSV",
                "p_sDate": f"{today} 05:00:00",
                "p_eDate": f"{today} 17:00:00",
            }

            auth = HttpNegotiateAuth() if HAS_SSPI else None

            res = requests.get(
                REPORT_URL.split("&")[0],
                params=params,
                auth=auth,
                timeout=30,
            )
            res.raise_for_status()

            raw_text = res.text.lstrip("\ufeff")
            lines = raw_text.splitlines()
            if not lines:
                return {"ok": False, "error": "Empty Response"}

            reader = csv.DictReader(lines)
            valid_times = []
            for row in reader:
                t_date = (row.get("t_date") or "").strip()
                min_time = (row.get("min_Time") or "").strip()
                if not t_date or not min_time:
                    continue

                dt_str = f"{t_date} {min_time}"
                parsed = None
                for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
                    try:
                        parsed = datetime.strptime(dt_str, fmt)
                        break
                    except ValueError:
                        continue

                if parsed:
                    valid_times.append(parsed)

            if not valid_times:
                return {"ok": False, "error": "No Data Found"}

            latest_time = max(valid_times)
            plus_9 = latest_time + timedelta(hours=9)

            result = {
                "ok": True,
                "latest_time": latest_time.strftime("%Y/%m/%d %H:%M"),
                "plus_9_time": plus_9.strftime("%Y/%m/%d %H:%M"),
            }
            TimeRecord._save_today_cache(result)
            return result

        except Exception as e:
            print("fetch_today_record error:", repr(e))
            return {"ok": False, "error": str(e)[:40]}
        