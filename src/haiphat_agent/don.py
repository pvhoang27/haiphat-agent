"""Đơn hàng: ghi thông tin, tóm tắt, báo giá. Thuần Python, không LLM.

Đơn lưu trong state dạng dict (checkpointer cần dữ liệu đơn giản). Khi tính thì đổi sang `Order`
của haiphat_core — mọi con số đều do haiphat_core tính, LLM không tự tính.
"""

from __future__ import annotations

from dataclasses import asdict, replace

from haiphat_core.rules import (
    BAT_CARO,
    BAT_XAM,
    GIA_BAT_M2,
    GIA_PHU_KIEN,
    Order,
    Tam,
    fm,
    so_phu_kien,
    thieu_de_gui_sheet,
    tien,
    tien_bat,
    tong_dien_tich,
    tong_tien,
)

SO_DO_MIN, SO_DO_MAX = 0.3, 20  # mét. Ngoài khoảng này gần như chắc chắn là nhầm đơn vị (cm, hoặc "3" → 0.03)
RONG = {"", "none", "null", "anh/chị", "khách"}  # giá trị model nhỏ hay điền cho trường nó không biết
CHU_MAU = ("người nhận", "số điện thoại", "địa chỉ nhận", "ghi chú", "tên khách", "chưa có", "chưa biết")


class LoiDon(ValueError):
    """Thông tin không hợp lệ. Nội dung lỗi được gửi lại cho LLM để nó tự sửa."""


def tu_dict(don: dict | None) -> Order:
    """Dict trong state → `Order`."""
    d = dict(don or {})
    return Order(tams=[Tam(**t) for t in d.pop("tams", [])], **d)


def _rong(v):
    return None if v is None or (isinstance(v, str) and v.strip().lower() in RONG) else v


def doc_loai(loai: str | None) -> str | None:
    """'xám' / 'bạt xám' / 'caro' / 'trong suốt' → tên loại chuẩn; trống → None."""
    if (loai := _rong(loai)) is None:
        return None
    s = loai.lower()
    if "xám" in s or "xam" in s:
        return BAT_XAM
    if "caro" in s or "trong" in s:
        return BAT_CARO
    raise LoiDon(f"Không có loại '{loai}'. Shop chỉ có 'xám' hoặc 'caro' (trong suốt caro).")


def ghi_tam(don: dict | None, ngang, cao, loai: str | None = None, so_luong: int = 1) -> dict:
    """Thêm 1 tấm; tấm cùng kích thước đã có thì cập nhật loại và số lượng."""
    try:
        ngang, cao = float(ngang), float(cao)
    except (TypeError, ValueError):
        raise LoiDon(f"ngang={ngang!r}, cao={cao!r} phải là SỐ mét (vd ngang=4, cao=3).") from None
    if not (SO_DO_MIN <= ngang <= SO_DO_MAX and SO_DO_MIN <= cao <= SO_DO_MAX):
        raise LoiDon(f"ngang={ngang:g}, cao={cao:g} không hợp lệ. Số đo tính bằng MÉT, từ {SO_DO_MIN:g} đến "
                     f"{SO_DO_MAX}: khách ghi \"cao 3\" → cao=3; ghi 250 (cm) → 2.5.")
    loai = doc_loai(loai)
    o = tu_dict(don)
    qty = int(_rong(so_luong) or 1)
    if any((t.ngang, t.cao) == (ngang, cao) for t in o.tams):
        tams = [replace(t, loai=loai or t.loai, qty=qty) if (t.ngang, t.cao) == (ngang, cao) else t for t in o.tams]
    else:
        tams = [*o.tams, Tam(ngang, cao, loai, qty)]
    return asdict(replace(o, tams=tams, mua_bat=True))


def _co_khong(v) -> bool | None:
    """'có' / 'true' / True → True; 'không' / 'false' / False → False; trống → None."""
    if isinstance(v, bool) or _rong(v) is None:
        return v if isinstance(v, bool) else None
    s = str(v).strip().lower()
    if s in ("có", "co", "true", "1", "chia"):
        return True
    if s in ("không", "khong", "false", "0"):
        return False
    raise LoiDon(f"chia_2_bo = '{v}' không rõ: dùng 'có' (chia 2 bộ) hoặc 'không' (để 1 bộ).")


def ghi_thong_tin(don: dict | None, *, loai=None, ten=None, sdt=None, dia_chi=None, ghi_chu=None,
                  chia_2_bo=None, so_bo_phu_kien=None) -> dict:
    """Ghi các trường khách vừa cho; trường trống thì giữ nguyên. `loai` áp cho các tấm chưa có loại."""
    o = tu_dict(don)
    moi = {k: str(v).strip() for k, v in dict(ten=ten, sdt=sdt, dia_chi=dia_chi, ghi_chu=ghi_chu).items()
           if _rong(v) is not None}
    for k in ("ten", "dia_chi"):  # model nhỏ hay chép chữ mô tả tham số ("tên người nhận") làm giá trị
        if k in moi and any(c in moi[k].lower() for c in CHU_MAU):
            raise LoiDon(f"{k} = '{moi[k]}' là chữ mẫu, không phải thông tin khách. Chỉ điền khi khách đã nói.")
    if "sdt" in moi:
        so = "".join(c for c in moi["sdt"] if c.isdigit())
        if not 9 <= len(so) <= 11:
            raise LoiDon(f"sdt = '{moi['sdt']}' không phải số điện thoại (9–11 chữ số). Chỉ điền khi khách đã gửi.")
        moi["sdt"] = so
    if _rong(so_bo_phu_kien) is not None:
        try:
            moi["phu_kien"] = int(so_bo_phu_kien)
        except ValueError:
            raise LoiDon(f"so_bo_phu_kien = '{so_bo_phu_kien}' phải là số (vd 2).") from None
    tams = o.tams
    if (chia_2_bo := _co_khong(chia_2_bo)) is not None:
        if not any(t.lon for t in tams):
            raise LoiDon("Không có tấm nào ngang > 6m nên không cần chọn chia 2 bộ.")
        tams = [replace(t, chia=chia_2_bo) if t.lon else t for t in tams]
    if loai := doc_loai(loai):
        tams = [replace(t, loai=t.loai or loai) for t in tams]
    return asdict(replace(o, tams=tams, **moi))


def tom_tat(don: dict | None) -> str:
    """Đơn hiện tại + còn thiếu gì (để LLM đọc)."""
    o = tu_dict(don)
    dong = []
    for i, t in enumerate(o.tams, 1):
        sl = f" × {t.qty} tấm" if t.qty > 1 else ""
        chia = "" if not t.lon else {True: " · chia 2 bộ", False: " · để 1 bộ"}.get(t.chia, " · CHƯA chọn chia bộ")
        dong.append(f"- Tấm {i}: ngang {fm(t.ngang)}m × cao {fm(t.cao)}m{sl} · {t.loai or 'CHƯA chọn loại'}{chia}")
    for nhan, v in (("Phụ kiện", o.phu_kien), ("Tên", o.ten), ("SĐT", o.sdt), ("Địa chỉ", o.dia_chi),
                    ("Ghi chú", o.ghi_chu)):
        if v not in (None, ""):
            dong.append(f"- {nhan}: {v}")
    thieu = thieu_de_gui_sheet(o)
    bao_gia_can = {"kích thước bạt", "loại bạt", "chia 2 bộ hay để nguyên 1 bộ"}
    can_bao_gia = [x for x in thieu if x in bao_gia_can]
    can_len_don = [x for x in thieu if x not in bao_gia_can]
    return "\n".join([*(dong or ["- (chưa có gì)"]),
                      f"Còn thiếu để BÁO GIÁ: {', '.join(can_bao_gia) or 'không — gọi bao_gia được'}",
                      f"Còn thiếu để LÊN ĐƠN (chỉ hỏi khi khách đã chốt mua): {', '.join(can_len_don) or 'không'}"])


def _tinh(o: Order, chia: bool) -> list[str]:
    so = lambda n: tien(n).removesuffix(" đồng")  # noqa: E731 — 35000 → "35.000"
    dt, bo = fm(tong_dien_tich(o)), so_phu_kien(o, chia)
    return [f"Diện tích: {dt}m²",
            f"Tiền bạt: {dt} × {so(GIA_BAT_M2)} = {tien(tien_bat(o))}",
            f"{bo} bộ phụ kiện: {bo} × {so(GIA_PHU_KIEN)} = {tien(bo * GIA_PHU_KIEN)}",
            "Miễn phí ship toàn quốc",
            f"Tổng: {tien(tong_tien(o, chia))}"]


def bao_gia(don: dict | None) -> str:
    """Câu báo giá soạn sẵn. Tấm ngang > 6m chưa chọn chia → báo cả 2 phương án."""
    o = tu_dict(don)
    if not o.co_bat:
        raise LoiDon("Đơn chưa có kích thước. Khách đã nói số đo → GỌI ghi_tam trước rồi gọi lại bao_gia; "
                     "khách chưa nói → hỏi số đo chiều ngang và chiều cao.")
    mo_ta = "; ".join(f"{t.loai or 'bạt'} ngang {fm(t.ngang)}m × cao {fm(t.cao)}m"
                      + (f" × {t.qty} tấm" if t.qty > 1 else "") for t in o.tams)
    dong = [f"Dạ em báo giá {mo_ta} ạ:"]
    if o.con_tam_chua_chon_chia():
        chia = ", ".join(f"{fm(t.ngang)}m = {fm(t.chia_doi()[0])}m + {fm(t.chia_doi()[1])}m"
                         for t in o.tams if t.lon and t.chia is None)
        dong += ["", "Phương án 1 — để nguyên 1 bộ:", *_tinh(o, False),
                 "", f"Phương án 2 — chia 2 bộ ({chia}):", *_tinh(o, True),
                 "", "Anh/chị chọn để nguyên 1 bộ hay chia 2 bộ ạ?"]
    else:
        dong += [*_tinh(o, True), "Anh/chị chốt để em lên đơn luôn ạ?"]
    return "\n".join(dong)
