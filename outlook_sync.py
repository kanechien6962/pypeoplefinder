"""PyFinder - Outlook Contact Sync (manual trigger with progress)"""
import pythoncom
import win32com.client
import json
import base64
import time
import sys
from pathlib import Path
from typing import Callable, Optional, List, Dict

from config import APP_DATA_DIR, CONTACTS_ENC, XOR_KEY


# MAPI property tag for proxy addresses (all SMTP addresses)
PR_EMS_AB_PROXY_ADDRESSES = "http://schemas.microsoft.com/mapi/proptag/0x800F101E"


def classify_group(dept: str) -> str:
    """Classify department into group (same logic as AddressBook)."""
    if not dept:
        return "其他"

    d = dept.lower()

    business_kw = ["am", "車載", "oled", "lcd", "computing", "工控", "業務", "應用", "產品事業", "靜電", "軟體開發", "h", "行銷", "新事業"]
    rdc_kw = ["cad", "eda", "emc", "ic佈局", "pmic", "soc", "研發", "專案", "產品開發", "設計服務", "數位設計", "類比", "數一", "類二", "系統工程"]
    fa_kw = ["資訊", "人資", "財務", "總務", "採購", "hr", "test"]
    ops_kw = ["可靠度", "生產", "法務", "品質", "客戶", "封裝", "後段", "產品工程", "測試", "靜電防護", "生管", "元件"]
    ceo_kw = ["總經理", "策略", "投資"]

    if any(k.lower() in d for k in ceo_kw):
        return "總經理"
    elif any(k.lower() in d for k in business_kw):
        return "業務發展中心"
    elif any(k.lower() in d for k in rdc_kw):
        return "研發中心"
    elif any(k.lower() in d for k in fa_kw):
        return "財務行政中心"
    elif any(k.lower() in d for k in ops_kw):
        return "營運管理中心"

    return "其他"


def sync_contacts(progress_callback: Optional[Callable[[int, int, str], None]] = None) -> Dict:
    """
    Sync contacts from Outlook Global Address List.
    
    Args:
        progress_callback: Called with (current, total, status_message)
    
    Returns:
        Dict with keys: success (bool), count (int), elapsed (float), error (str or None)
    """
    pythoncom.CoInitialize()
    start_time = time.time()

    try:
        outlook = win32com.client.Dispatch("Outlook.Application")
        namespace = outlook.GetNamespace("MAPI")
    except Exception as e:
        return {"success": False, "count": 0, "elapsed": 0, "error": f"Outlook 連線失敗: {e}"}

    seen = set()
    results: List[Dict] = []
    total_processed = 0

    try:
        # Find Global Address List
        gal = None
        for addr_list in namespace.AddressLists:
            name = addr_list.Name
            if "Global" in name or "全域" in name:
                gal = addr_list
                break

        if gal is None:
            return {"success": False, "count": 0, "elapsed": time.time() - start_time, "error": "找不到全域通訊清單"}

        entries = gal.AddressEntries
        count = entries.Count

        if progress_callback:
            progress_callback(0, count, f"找到 {count} 筆資料，開始同步...")

        for i in range(1, count + 1):  # COM is 1-based
            if progress_callback and i % 50 == 0:
                progress_callback(i, count, f"處理中... {i}/{count}")

            try:
                entry = entries.Item(i)

                if entry.Type != "EX":
                    continue

                user = entry.GetExchangeUser()
                if not user:
                    continue

                # Basic info
                name = user.Name or ""
                email = user.PrimarySmtpAddress or ""
                department = user.Department or ""
                location = user.OfficeLocation or ""
                group = classify_group(department)

                # All SMTP addresses (proxy addresses)
                emails = []
                try:
                    pa = entry.PropertyAccessor
                    proxy_list = pa.GetProperty(PR_EMS_AB_PROXY_ADDRESSES)
                    if proxy_list:
                        for addr in proxy_list:
                            if addr.startswith("SMTP:") or addr.startswith("smtp:"):
                                emails.append(addr.replace("SMTP:", "").replace("smtp:", ""))
                except Exception:
                    pass

                key = email.lower() if email else None
                if not key or key in seen:
                    continue

                seen.add(key)
                total_processed += 1

                results.append({
                    "Name": name,
                    "Email": email,
                    "Department": department,
                    "Location": location,
                    "Group": group,
                    "All Emails": ";".join(emails),
                })

            except Exception as e:
                # Skip individual errors
                continue

        # Encrypt and save
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

        json_text = json.dumps(results, ensure_ascii=False, separators=(",", ":"))
        plain_bytes = json_text.encode("utf-8")
        encrypted_bytes = bytes(
            value ^ XOR_KEY[index % len(XOR_KEY)]
            for index, value in enumerate(plain_bytes)
        )
        payload = {
            "algorithm": "repeating-key XOR + Base64",
            "data": base64.b64encode(encrypted_bytes).decode("ascii"),
        }

        with open(CONTACTS_ENC, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        elapsed = time.time() - start_time

        if progress_callback:
            progress_callback(count, count, f"完成！共 {len(results)} 筆聯絡人 ({elapsed:.1f}秒)")

        return {
            "success": True,
            "count": len(results),
            "elapsed": elapsed,
            "error": None
        }

    except Exception as e:
        elapsed = time.time() - start_time
        return {"success": False, "count": 0, "elapsed": elapsed, "error": f"同步失敗: {e}"}