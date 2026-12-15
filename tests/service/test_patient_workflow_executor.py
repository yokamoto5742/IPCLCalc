from unittest.mock import Mock

import pytest

from service.patient_service import PatientService
from service.patient_workflow_executor import PatientWorkflowExecutor


@pytest.fixture
def patient_data() -> dict[str, str]:
    return {
        'id': 'P12345', 'name': '山田太郎', 'sex': '男性', 'eye': '右眼',
        'surgery_date': '20240115', 'birthday': '19800515',
    }


@pytest.fixture
def executor() -> PatientWorkflowExecutor:
    save_service = Mock()
    save_service.save_draft.return_value = True
    return PatientWorkflowExecutor(
        auth_service=Mock(),
        patient_service=PatientService(),
        lens_calculator_service=Mock(),
        save_service=save_service,
        progress_window=Mock(),
    )


def test_execute_returns_true_when_all_steps_succeed(executor, patient_data):
    success, _ = executor.execute(Mock(), 1, 1, patient_data)

    assert success is True


def test_execute_returns_false_when_sex_selection_fails(executor, patient_data):
    page = Mock()
    page.locator.side_effect = Exception("性別の選択肢が見つからない")
    page.click.side_effect = Exception("性別の選択肢が見つからない")

    success, _ = executor.execute(page, 1, 1, patient_data)

    assert success is False
    executor.save_service.save_draft.assert_not_called()


def test_execute_returns_false_when_surgery_date_input_fails(executor, patient_data):
    page = Mock()
    page.get_by_label.return_value.type.side_effect = Exception("手術日の入力欄が見つからない")
    page.locator.return_value.first.type.side_effect = Exception("手術日の入力欄が見つからない")

    success, _ = executor.execute(page, 1, 1, patient_data)

    assert success is False
    executor.save_service.save_draft.assert_not_called()


def test_execute_returns_false_when_birthday_input_fails(executor, patient_data):
    page = Mock()
    page.frame_locator.return_value.locator.return_value.first.type.side_effect = Exception("誕生日の入力欄が見つからない")

    success, _ = executor.execute(page, 1, 1, patient_data)

    assert success is False
    executor.save_service.save_draft.assert_not_called()
