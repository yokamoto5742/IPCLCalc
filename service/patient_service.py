import logging

from playwright.sync_api import Locator, Page

logger = logging.getLogger(__name__)


class PatientService:
    @staticmethod
    def fill_patient_info(page: Page, data: dict) -> None:
        page.wait_for_load_state('networkidle')

        page.get_by_label("患者ID").fill(data['id'])
        PatientService._select_sex(page, data['sex'])
        PatientService._fill_surgery_date(page, data['surgery_date'])

    @staticmethod
    def _select_sex(page: Page, sex: str) -> None:
        try:
            page.locator('#select2-order-sex-container').click()
            options = page.locator('li.select2-results__option')
            options.first.wait_for(state='visible')
            options.nth(0 if sex == '男性' else 1).click()
        except Exception:
            logger.warning("性別の選択に失敗したため、別の方法で再試行します")
            page.get_by_label("性別*").click()
            page.click(f'li:has-text("{sex}")')

    @staticmethod
    def _fill_surgery_date(page: Page, surgery_date: str) -> None:
        surgery_date_formatted = PatientService._convert_date_format(surgery_date)
        try:
            PatientService._type_date(page.get_by_label("手術日"), surgery_date_formatted)
        except Exception:
            logger.warning("手術日の入力に失敗したため、別の方法で再試行します")
            PatientService._type_date(page.locator('input[name*="surgery"]').first, surgery_date_formatted)
        logger.info(f"手術日を入力しました: {surgery_date_formatted}")

    @staticmethod
    def fill_birthday(page: Page, birthday: str) -> None:
        frame = page.frame_locator('#calculatorFrame')
        birthday_formatted = PatientService._convert_date_format(birthday)
        PatientService._type_date(frame.locator('input[placeholder="dd/mm/yyyy"]').first, birthday_formatted)
        logger.info(f"誕生日を入力しました: {birthday_formatted}")

    @staticmethod
    def _type_date(date_input: Locator, formatted_date: str) -> None:
        date_input.click()
        date_input.type(formatted_date, delay=100)
        date_input.press('Enter')

    @staticmethod
    def _convert_date_format(date_value):
        date_str = str(date_value)
        if len(date_str) == 8:
            year = date_str[0:4]
            month = date_str[4:6]
            day = date_str[6:8]
            return f"{day}/{month}/{year}"
        return str(date_value)
