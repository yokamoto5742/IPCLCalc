from unittest.mock import Mock

import pytest

from service import patient_service


class TestPatientService:
    """PatientServiceのテストクラス"""

    @pytest.fixture
    def mock_page(self):
        """Playwrightのページモックを提供するフィクスチャ"""
        page = Mock()
        page.locator.return_value = Mock()
        return page

    @pytest.fixture
    def patient_data(self):
        """患者データのフィクスチャ"""
        return {
            'id': 'P12345',
            'sex': '男性',
            'surgery_date': '20240115',
            'birthday': '05/15/1980'
        }

    def test_fill_patient_info_fills_patient_id(self, mock_page, patient_data):
        """患者IDが正しく入力されることを確認"""
        patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.get_by_label.assert_any_call("患者ID")
        mock_page.get_by_label.return_value.fill.assert_any_call('P12345')

    def test_fill_patient_info_waits_for_dom(self, mock_page, patient_data):
        """ネットワークアイドル状態を待機することを確認"""
        patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.wait_for_load_state.assert_called_with('networkidle')

    def test_fill_patient_info_with_male_sex(self, mock_page, patient_data):
        """男性の性別選択が正しく行われることを確認"""
        patient_data['sex'] = '男性'

        patient_service.fill_patient_info(mock_page, patient_data)

        # Select2クリックを確認
        mock_page.locator.assert_any_call('#select2-order-sex-container')

    def test_fill_patient_info_with_female_sex(self, mock_page, patient_data):
        """女性の性別選択が正しく行われることを確認"""
        patient_data['sex'] = '女性'

        patient_service.fill_patient_info(mock_page, patient_data)

        # Select2クリックを確認
        mock_page.locator.assert_any_call('#select2-order-sex-container')

    def test_fill_patient_info_fills_surgery_date(self, mock_page, patient_data):
        """手術日が正しく入力されることを確認"""
        patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.get_by_label.assert_any_call("手術日")

    def test_fill_patient_info_handles_sex_selection_error(self, mock_page, patient_data):
        """性別選択エラーを適切に処理することを確認"""
        mock_page.locator.side_effect = Exception("Element not found")

        # 最初の方法が失敗しても、別の方法で性別を選択することを確認
        patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.get_by_label.assert_any_call("性別*")
        mock_page.click.assert_called_once_with('li:has-text("男性")')

    def test_fill_patient_info_raises_when_sex_selection_fails_twice(self, mock_page, patient_data):
        """性別選択が2つの方法とも失敗した場合に例外を送出することを確認"""
        mock_page.locator.side_effect = Exception("Element not found")
        mock_page.click.side_effect = Exception("Option not found")

        with pytest.raises(Exception, match="Option not found"):
            patient_service.fill_patient_info(mock_page, patient_data)

    def test_fill_patient_info_handles_surgery_date_error(self, mock_page, patient_data):
        """手術日入力エラーを適切に処理することを確認"""
        mock_page.get_by_label.side_effect = [Mock(), Exception("Date field error"), Mock()]

        # 最初の方法が失敗しても、別の方法で手術日を入力することを確認
        patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.locator.assert_any_call('input[name*="surgery"]')

    def test_fill_patient_info_raises_when_surgery_date_fails_twice(self, mock_page, patient_data):
        """手術日入力が2つの方法とも失敗した場合に例外を送出することを確認"""
        mock_page.get_by_label.return_value.type.side_effect = Exception("Date field error")
        mock_page.locator.return_value.first.type.side_effect = Exception("Fallback date field error")

        with pytest.raises(Exception, match="Fallback date field error"):
            patient_service.fill_patient_info(mock_page, patient_data)

    def test_fill_birthday_converts_date_format(self, mock_page):
        """誕生日のフォーマット変換が正しく行われることを確認"""
        birthday = '19800515'  # YYYYMMDD

        mock_frame = Mock()
        mock_page.frame_locator.return_value = mock_frame
        mock_input = Mock()
        mock_frame.locator.return_value = mock_input

        patient_service.fill_birthday(mock_page, birthday)

        # yyyy/mm/dd形式に変換されてtypeで入力されることを確認
        mock_input.click.assert_called_once()
        mock_input.type.assert_called_once_with('1980/05/15', delay=100)
        mock_frame.locator.assert_called_once_with('#orderdetail-date_of_birth')

    def test_fill_birthday_presses_enter(self, mock_page):
        """誕生日入力後にEnterキーが押されることを確認"""
        birthday = '19900120'  # YYYYMMDD

        mock_frame = Mock()
        mock_page.frame_locator.return_value = mock_frame
        mock_input = Mock()
        mock_frame.locator.return_value = mock_input

        patient_service.fill_birthday(mock_page, birthday)

        mock_input.press.assert_called_once_with('Enter')

    def test_fill_birthday_waits_after_input(self, mock_page):
        """誕生日入力後の動作を確認"""
        birthday = '19851231'  # YYYYMMDD

        mock_frame = Mock()
        mock_page.frame_locator.return_value = mock_frame
        mock_input = Mock()
        mock_frame.locator.return_value = mock_input

        patient_service.fill_birthday(mock_page, birthday)

        # Enterキーが押されることを確認
        mock_input.press.assert_called_once_with('Enter')

    def test_fill_birthday_handles_invalid_format(self, mock_page):
        """無効な誕生日フォーマットでは入力せずに例外を送出することを確認"""
        mock_frame = Mock()
        mock_page.frame_locator.return_value = mock_frame
        mock_input = Mock()
        mock_frame.locator.return_value = mock_input

        with pytest.raises(ValueError, match="日付の形式が不正です"):
            patient_service.fill_birthday(mock_page, 'invalid-date')

        mock_input.type.assert_not_called()

    def test_fill_patient_info_raises_when_surgery_date_is_hash_marks(self, mock_page, patient_data):
        """Excel の #### が手術日に入っている場合、入力せずに例外を送出することを確認"""
        patient_data['surgery_date'] = '#' * 255

        with pytest.raises(ValueError, match="日付の形式が不正です"):
            patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.get_by_label.return_value.type.assert_not_called()

    def test_fill_patient_info_accepts_slash_date(self, mock_page, patient_data):
        """yyyy/mm/dd 形式の手術日はそのまま入力することを確認"""
        patient_data['surgery_date'] = '2024/01/15'

        patient_service.fill_patient_info(mock_page, patient_data)

        mock_page.get_by_label.return_value.type.assert_called_once_with('2024/01/15', delay=100)

    def test_fill_birthday_handles_frame_not_found(self, mock_page):
        """フレームが見つからない場合を適切に処理することを確認"""
        birthday = '19950310'  # YYYYMMDD

        mock_frame = Mock()
        mock_input = Mock()
        mock_input.type.side_effect = Exception("Frame not found")
        mock_frame.locator.return_value = mock_input
        mock_page.frame_locator.return_value = mock_frame

        with pytest.raises(Exception, match="Frame not found"):
            patient_service.fill_birthday(mock_page, birthday)

    def test_fill_patient_info_with_empty_data(self, mock_page):
        """手術日が空の場合は例外を送出することを確認"""
        empty_data = {
            'id': '',
            'sex': '',
            'surgery_date': ''
        }

        with pytest.raises(ValueError, match="日付の形式が不正です"):
            patient_service.fill_patient_info(mock_page, empty_data)

        mock_page.get_by_label.assert_any_call("患者ID")

    @pytest.mark.parametrize("birthday,expected", [
        ('20000101', '2000/01/01'),
        ('19991231', '1999/12/31'),
        ('19850615', '1985/06/15'),
    ])
    def test_fill_birthday_date_conversion_parametrized(self, mock_page, birthday, expected):
        """様々な誕生日フォーマットの変換を確認"""
        mock_frame = Mock()
        mock_page.frame_locator.return_value = mock_frame
        mock_input = Mock()
        mock_frame.locator.return_value = mock_input

        patient_service.fill_birthday(mock_page, birthday)

        mock_input.type.assert_called_once_with(expected, delay=100)
