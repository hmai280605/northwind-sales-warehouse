"""Gửi email cảnh báo khi một task thất bại (sau khi đã hết lượt chạy lại).

Cấu hình trong .env: ALERT_EMAIL_FROM, ALERT_EMAIL_APP_PASSWORD, ALERT_EMAIL_TO.
Thiếu một trong ba thì cảnh báo chỉ ghi vào log của task.
"""
import logging
import os
import smtplib
from email.message import EmailMessage

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

log = logging.getLogger(__name__)


def gui(tieu_de, noi_dung):
    """Trả về True nếu đã gửi. Lỗi khi gửi không làm hỏng pipeline."""
    nguoi_gui = os.getenv("ALERT_EMAIL_FROM", "").strip()
    # Google hiển thị mật khẩu ứng dụng thành 4 nhóm chữ, bỏ khoảng trắng khi dùng.
    mat_khau = "".join(os.getenv("ALERT_EMAIL_APP_PASSWORD", "").split())
    nguoi_nhan = [x.strip() for x in os.getenv("ALERT_EMAIL_TO", "").split(",") if x.strip()]
    if not (nguoi_gui and mat_khau and nguoi_nhan):
        log.warning("Chưa cấu hình email, chỉ ghi log: %s\n%s", tieu_de, noi_dung)
        return False

    try:
        thu = EmailMessage()
        thu["Subject"] = tieu_de
        thu["From"] = nguoi_gui
        thu["To"] = ", ".join(nguoi_nhan)
        thu.set_content(noi_dung)
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(nguoi_gui, mat_khau)
            smtp.send_message(thu)
    except smtplib.SMTPAuthenticationError:
        log.error("Gmail từ chối đăng nhập: kiểm tra ALERT_EMAIL_FROM và mật khẩu ứng dụng.")
        return False
    except Exception as error:
        log.error("Không gửi được email cảnh báo: %s", type(error).__name__)
        return False
    log.info("Đã gửi email cảnh báo tới %d người.", len(nguoi_nhan))
    return True


def bao_loi(context):
    """Dùng làm on_failure_callback trong default_args của DAG."""
    ti = context["task_instance"]
    gui(
        f"[Northwind] Pipeline lỗi ở bước {ti.task_id}",
        "Pipeline Northwind vừa bị lỗi.\n\n"
        f"DAG: {ti.dag_id}\n"
        f"Task: {ti.task_id}\n"
        f"Lần chạy: {context['run_id']}\n\n"
        "Các bước phía sau đã dừng. Mở Airflow, bấm vào ô đỏ, xem tab Logs.\n",
    )
