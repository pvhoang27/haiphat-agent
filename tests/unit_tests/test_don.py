"""Ghi đơn / báo giá — thuần Python, không LLM."""

import pytest

from haiphat_agent import don as D


def test_bao_gia_tam_lon_co_2_phuong_an():
    d = D.ghi_tam(None, 7, 3, "xám")
    assert "975.000 đồng" in D.bao_gia(d) and "1.215.000 đồng" in D.bao_gia(d)
    d = D.ghi_thong_tin(d, chia_2_bo="có", so_bo_phu_kien="")
    assert "Tổng: 1.215.000 đồng" in D.bao_gia(d) and "975.000" not in D.bao_gia(d)


def test_nhieu_tam_so_le():
    d = D.ghi_tam(None, 3.5, 3.5, "bạt xám")
    d = D.ghi_tam(d, 4, 2.5, "trong suốt", 2)
    assert "Tổng: 1.848.750 đồng" in D.bao_gia(d)  # 32,25 m² → 1.128.750 + 3 bộ 720.000


def test_cung_kich_thuoc_thi_cap_nhat_loai_sau():
    d = D.ghi_tam(None, 4, 3)
    d = D.ghi_thong_tin(d, loai="xám", ten="anh/chị", sdt="")
    assert len(d["tams"]) == 1 and d["tams"][0]["loai"] == "bạt xám" and d["ten"] is None


@pytest.mark.parametrize("ngang, cao, loai, loi", [
    (250, 150, "", "MÉT"),
    (4, 0.03, "", "MÉT"),  # lỗi thật của qwen3 1.7B: "cao 3" → 0.03
    ("4m", 3, "", "SỐ"),
    (4, 3, "xanh", "Không có loại"),
])
def test_thong_tin_sai(ngang, cao, loai, loi):
    with pytest.raises(D.LoiDon, match=loi):
        D.ghi_tam({}, ngang, cao, loai)


def test_chua_co_kich_thuoc():
    with pytest.raises(D.LoiDon, match="số đo"):
        D.bao_gia({})


@pytest.mark.parametrize("truong", [{"ten": "tên người nhận"}, {"dia_chi": "địa chỉ nhận hàng"},
                                    {"sdt": "số điện thoại"}])
def test_chu_mau_bi_tu_choi(truong):  # lỗi thật: model chép mô tả tham số làm giá trị
    with pytest.raises(D.LoiDon):
        D.ghi_thong_tin(D.ghi_tam(None, 4, 3), **truong)


def test_sdt_chuan_hoa():
    assert D.ghi_thong_tin({}, sdt="0912 345 678")["sdt"] == "0912345678"
