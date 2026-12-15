from playwright.sync_api import Page

FRAME = '#calculatorFrame'

EYE_SIDES = {'両眼': ['r', 'l'], '右眼': ['r'], '左眼': ['l']}

# 入力欄の名前 → CSV データのキー (前に r_ / l_ を付けて使う)
MEASUREMENT_FIELDS = {
    'spherical': 'sph',
    'cylinder': 'cyl',
    'axis': 'axis',
    'acd': 'acd',
    'pachy': 'pachy',
    'clr': 'clr',
    'k1': 'k1',
    'k1_axis': 'k1_axis',
    'k2': 'k2',
    'sia': 'sia',
    'ins': 'ins',
}
ATA_WTW_FIELDS = {
    'ata': 'ata',
    'casia_manual': 'casia_wtw_m',
    'caliper_manual': 'caliper_wtw',
}


class LensCalculatorService:
    @staticmethod
    def open_lens_calculator(page: Page) -> None:
        page.click('button:has-text("レンズ計算・注文")')
        page.frame_locator(FRAME).locator('body').wait_for(state='visible')

    @staticmethod
    def select_eye_tab(page: Page, eye: str) -> None:
        if eye not in EYE_SIDES:
            raise ValueError(f"眼の値が不正です: {eye}")

        frame = page.frame_locator(FRAME)
        frame.locator(f'a:has-text("{eye}")').click()

        if eye == '両眼':
            backup_checkbox = frame.locator('input[type="checkbox"][name="OrderDetail[include_backup]"]')
            if not backup_checkbox.is_checked():
                backup_checkbox.check()

    @staticmethod
    def fill_measurement_data(page: Page, data: dict, eye: str) -> None:
        LensCalculatorService._fill_fields(page, data, eye, MEASUREMENT_FIELDS)

    @staticmethod
    def select_lens_type(page: Page, data: dict, eye: str) -> None:
        frame = page.frame_locator(FRAME)
        for side in EYE_SIDES[eye]:
            lens = 'IPCL V2.0 Mono' if float(data[f'{side}_cyl']) == 0 else 'IPCL V2.0 Toric'
            frame.locator(f'input[name="OrderDetail[ipcl_{side}]"][value="{lens}"]').check()

    @staticmethod
    def fill_ata_wtw_data(page: Page, data: dict, eye: str) -> None:
        LensCalculatorService._fill_fields(page, data, eye, ATA_WTW_FIELDS)

    @staticmethod
    def _fill_fields(page: Page, data: dict, eye: str, fields: dict[str, str]) -> None:
        frame = page.frame_locator(FRAME)
        for side in EYE_SIDES[eye]:
            for field, key in fields.items():
                frame.locator(f'input[name="OrderDetail[{side}_{field}]"]').fill(data[f'{side}_{key}'])

    @staticmethod
    def click_calculate_button(page: Page) -> None:
        frame = page.frame_locator(FRAME)
        frame.locator('button#btn-calculate').click()
