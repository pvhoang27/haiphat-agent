"""Tools của agent.

- Docstring + `Args:` là mô tả LLM đọc để biết khi nào gọi, truyền gì (`parse_docstring=True`).
- `runtime: ToolRuntime` do LangGraph tự truyền, LLM không thấy: đọc state (`runtime.state.don`), `tool_call_id`.
- Tool sửa state bằng cách trả `Command(update=...)`, kèm `ToolMessage` cùng `tool_call_id`.
- Tham số phẳng, tuỳ chọn để kiểu chữ: qwen3 1.7B điền sai object lồng nhau và hay điền "" vào mọi trường.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.prebuilt import ToolRuntime
from langgraph.types import Command, interrupt

from . import don as D
from .context import Context
from .state import State

Runtime = ToolRuntime[Context, State]


def _cap_nhat(runtime: Runtime, sua_don) -> Command:
    """Chạy `sua_don(don cũ)`, ghi đơn mới vào state; lỗi → giữ đơn cũ, báo lỗi để LLM sửa."""
    try:
        don = sua_don(runtime.state.don)
    except D.LoiDon as e:
        return Command(update={"messages": [ToolMessage(f"LỖI: {e}", tool_call_id=runtime.tool_call_id)]})
    return Command(update={"don": don, "messages": [
        ToolMessage("Đã ghi.\n" + D.tom_tat(don), tool_call_id=runtime.tool_call_id)]})


@tool(parse_docstring=True)
def ghi_tam(runtime: Runtime, ngang: float, cao: float, loai: str = "", so_luong: int = 1) -> Command:
    """Ghi 1 tấm bạt khách muốn vào đơn. Nhiều kích thước khác nhau thì gọi mỗi kích thước 1 lần.

    Args:
        ngang: chiều ngang, số MÉT ("ngang 4" → 4; 250 cm → 2.5).
        cao: chiều cao, số MÉT.
        loai: "xám" hoặc "caro" nếu khách đã nói, không thì "".
        so_luong: số tấm cùng kích thước này.
    """
    return _cap_nhat(runtime, lambda don: D.ghi_tam(don, ngang, cao, loai, so_luong))


@tool(parse_docstring=True)
def ghi_thong_tin(runtime: Runtime, loai: str = "", ten: str = "", sdt: str = "", dia_chi: str = "",
                  ghi_chu: str = "", chia_2_bo: str = "", so_bo_phu_kien: str = "") -> Command:
    """Ghi thông tin khác khách vừa cho vào đơn. Chỉ điền cái khách VỪA nói, còn lại để trống.

    Args:
        loai: "xám" hoặc "caro" khi khách chọn loại sau khi đã gửi số đo.
        ten: tên khách đã nói, vd "Nam". Khách chưa nói thì để "".
        sdt: số điện thoại khách đã gửi, vd "0912345678". Chưa gửi thì để "".
        dia_chi: địa chỉ khách đã gửi, vd "12 Lê Lợi, Hà Nội". Chưa gửi thì để "".
        ghi_chu: ghi chú khách dặn; khách nói không có thì "không".
        chia_2_bo: "có" = chia 2 bộ, "không" = để 1 bộ (tấm ngang > 6m).
        so_bo_phu_kien: số bộ phụ kiện, chỉ khi khách nói rõ.
    """
    return _cap_nhat(runtime, lambda don: D.ghi_thong_tin(
        don, loai=loai, ten=ten, sdt=sdt, dia_chi=dia_chi, ghi_chu=ghi_chu,
        chia_2_bo=chia_2_bo, so_bo_phu_kien=so_bo_phu_kien))


@tool
def bao_gia(runtime: Runtime) -> Command:
    """Tính giá đơn hiện tại theo bảng giá shop và GỬI THẲNG câu báo giá cho khách.

    Gọi khi đơn đủ kích thước + loại bạt. KHÔNG bao giờ tự tính hay tự viết số tiền — luôn dùng tool này.
    """
    try:
        cau = D.bao_gia(runtime.state.don)
    except D.LoiDon as e:
        return Command(update={"messages": [ToolMessage(f"LỖI: {e}", tool_call_id=runtime.tool_call_id)]})
    # "return direct": câu báo giá do code soạn đi thẳng tới khách, LLM không viết lại (tránh sai số / bịa thêm)
    return Command(update={"messages": [
        ToolMessage("Đã gửi báo giá cho khách.", tool_call_id=runtime.tool_call_id), AIMessage(cau)]})


@tool(parse_docstring=True)
def goi_nguoi(runtime: Runtime, ly_do: str, cau_nhap: str = "") -> Command:
    """Chuyển câu khách cho nhân viên trả lời.

    Dùng khi: xin giảm giá, đổi trả, bảo hành, hoá đơn, lắp đặt tận nơi, phàn nàn, hỏi việc không có thông tin,
    hoặc không chắc. KHÔNG dùng khi chỉ thiếu thông tin (khi đó tự hỏi khách).

    Args:
        ly_do: vì sao cần người.
        cau_nhap: câu bạn định trả lời, để nhân viên sửa.
    """
    # Dừng graph tới khi nhân viên trả lời: graph.invoke(Command(resume="câu gửi khách"), config)
    tra_loi = interrupt({"ly_do": ly_do, "cau_nhap": cau_nhap})
    # Câu nhân viên = câu gửi khách (AIMessage) → graph.route_tools_output kết thúc lượt (như bao_gia).
    return Command(update={"messages": [
        ToolMessage(f"Nhân viên đã trả lời khách: {tra_loi}", tool_call_id=runtime.tool_call_id),
        AIMessage(tra_loi)]})


TOOLS = [ghi_tam, ghi_thong_tin, bao_gia, goi_nguoi]
