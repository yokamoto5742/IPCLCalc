import csv
import io
from pathlib import Path

# 患者データのキー → CSV の列名
COLUMN_MAP = {
    'name': 'name',
    'id': 'ID',
    'sex': 'sex',
    'birthday': 'birthday',
    'surgery_date': 'surgerydate',
    'eye': 'eye',
    # 右眼データ
    'r_sph': 'R_SPH',
    'r_cyl': 'R_Cyl',
    'r_axis': 'R_Axis',
    'r_acd': 'R_ACD',
    'r_pachy': 'R_Pachy(CCT)',
    'r_clr': 'R_CLR',
    'r_k1': 'R_K1(Kf)',
    'r_k1_axis': 'R_K1Axis',
    'r_k2': 'R_K2(Kf)',
    'r_sia': 'R_SIA',
    'r_ins': 'R_Ins',
    # 左眼データ
    'l_sph': 'L_SPH',
    'l_cyl': 'L_Cyl',
    'l_axis': 'L_Axis',
    'l_acd': 'L_ACD',
    'l_pachy': 'L_Pachy(CCT)',
    'l_clr': 'L_CLR',
    'l_k1': 'L_K1(Kf)',
    'l_k1_axis': 'L_K1Axis',
    'l_k2': 'L_K2(Kf)',
    'l_sia': 'L_SIA',
    'l_ins': 'L_Ins',
    # ATA/WTW データ
    'r_ata': 'R_\tATA',
    'r_casia_wtw_m': 'R_CASIA_WTW_M',
    'r_caliper_wtw': 'R_Caliper_WTW',
    'l_ata': 'L_\tATA',
    'l_casia_wtw_m': 'L_CASIA_WTW_M',
    'l_caliper_wtw': 'L_Caliper_WTW',
}


class CSVHandler:
    @staticmethod
    def read_csv_file(csv_path: Path) -> list[dict[str, str]]:
        # 途中でデコードに失敗して行が重複しないよう、先にファイル全体をデコードする
        try:
            text = csv_path.read_text(encoding='cp932')
        except UnicodeDecodeError:
            text = csv_path.read_text(encoding='utf-8')

        reader = csv.DictReader(io.StringIO(text, newline=''))
        return [{key: row[column] for key, column in COLUMN_MAP.items()} for row in reader]
