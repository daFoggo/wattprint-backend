// Build SOA-WattPrint-Slide.pptx (10 slides, 16:9). Run: node build-slides.js
const pptxgen = require("pptxgenjs");
const path = require("path");
const IMG = (n) => path.join(__dirname, "img", n + ".png");
const OUT = path.resolve(__dirname, "../SOA-WattPrint-Slide.pptx");

// wattprint profile of diagram-design (colours read from report/figures/*.svg)
const INK = "2D3142", MUTED = "5A6580", LINK = "2E5AA8", ACC = "BF4520", BG = "F5F5F5", WHITE = "FFFFFF", LINE = "D5D9E2";
const OK = "2F7D4F", PART = "B7791F", NO = "BF4520";
const HEAD = "Calibri", BODY = "Calibri", MONO = "Consolas"; // Geist lacks reliable Vietnamese glyphs and may be missing on the defence PC

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "SOA WattPrint - Slide bảo vệ";
pres.author = "Nhóm WattPrint";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

const footer = (color) => [
  { text: { text: "WattPrint · SOA", options: { x: 0.6, y: 7.05, w: 4, h: 0.3, fontFace: BODY, fontSize: 12, color, margin: 0 } } },
];
pres.defineSlideMaster({
  title: "LIGHT", background: { color: BG },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 1.15, fontFace: HEAD, fontSize: 32, bold: true, color: INK, align: "left", valign: "top", margin: 0 }, text: "" } },
    ...footer(MUTED),
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 12, color: MUTED, align: "right" },
});
pres.defineSlideMaster({ title: "DARK", background: { color: INK }, objects: [] });

const T = (s, text, o) => s.addText(text, Object.assign({ fontFace: BODY, fontSize: 20, color: INK, margin: 0, isTextBox: true, valign: "top" }, o));
const card = (s, x, y, w, h, o = {}) =>
  s.addShape(pres.ShapeType.roundRect, Object.assign({ x, y, w, h, rectRadius: 0.08, fill: { color: WHITE }, line: { color: LINE, width: 1 } }, o));
function slide(title, notes) {
  const s = pres.addSlide({ masterName: "LIGHT" });
  s.addText(title, { placeholder: "title" });
  s.addNotes(notes);
  return s;
}
const hdr = (t, align) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: INK }, fontFace: BODY, fontSize: 18, align: align || "left" } });
const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontFace: BODY, fontSize: 18, color: INK, fill: { color: WHITE } }, o) });
const tblOpts = (x, y, w, colW) => ({ x, y, w, colW, border: { type: "solid", pt: 0.75, color: LINE }, valign: "middle", margin: [0.06, 0.12, 0.06, 0.12] });
const chip = (s, x, y, w, label, color) => {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h: 0.4, rectRadius: 0.2, fill: { color }, line: { color, width: 0 } });
  T(s, label, { x, y, w, h: 0.4, fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
};

const node = (s, x, y, w, h, label, o = {}) => {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: o.fill || WHITE }, line: { color: o.line || INK, width: 1.5, dashType: o.dash || "solid" } });
  T(s, label, { x, y, w, h, fontSize: o.size || 20, bold: true, color: o.color || INK, align: "center", valign: "middle" });
};
// straight arrow; flip=true draws right-to-left; dash for returns
const arrow = (s, x1, y1, x2, y2, color, o = {}) => {
  s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1,
    line: { color, width: 2, endArrowType: o.noHead ? "none" : "triangle", dashType: o.dash || "solid" } });
};
const G2 = () => MUTED;
const lab = (s, text, x, y, w, o = {}) => T(s, text, Object.assign({ x, y, w, h: 0.32, fontFace: MONO, fontSize: 16, color: MUTED, align: "center", fill: { color: BG } }, o));

// ---------- 1. Title ----------
{
  const s = pres.addSlide({ masterName: "DARK" });
  T(s, "WattPrint", { x: 0.8, y: 1.0, w: 11.5, h: 1.3, fontFace: HEAD, fontSize: 72, bold: true, color: WHITE });
  T(s, "Hệ thống theo dõi điện năng hộ gia đình theo kiến trúc nhiều thành phần", { x: 0.8, y: 2.4, w: 10.5, h: 1.1, fontSize: 30, color: "DCE3F2" });
  T(s, "Học phần Kiến trúc hướng dịch vụ (SOA) · Bài tập lớn · Bảo vệ", { x: 0.8, y: 3.6, w: 11, h: 0.4, fontSize: 20, color: "AAB4CC" });
  const stats = [["57", "route REST của api"], ["14/14", "request Postman đạt"], ["6", "kịch bản lỗi đã đo"]];
  stats.forEach(([n, l], i) => {
    const x = 0.8 + i * 4.0;
    T(s, n, { x, y: 4.35, w: 3.6, h: 0.8, fontFace: HEAD, fontSize: 44, bold: true, color: "FFB89E" });
    T(s, l, { x, y: 5.15, w: 3.6, h: 0.4, fontSize: 20, color: "DCE3F2" });
  });
  T(s, "[Sinh viên 1], [MSSV]   ·   [Sinh viên 2], [MSSV]   ·   [Sinh viên 3], [MSSV]", { x: 0.8, y: 6.1, w: 11.8, h: 0.4, fontSize: 20, color: WHITE });
  T(s, "[Tên trường, khoa]   ·   Giảng viên: [Họ tên]", { x: 0.8, y: 6.55, w: 11.8, h: 0.4, fontSize: 18, color: "AAB4CC" });
  s.addNotes(
    "LỜI DẪN (30 giây). Chào thầy cô. Nhóm trình bày WattPrint: hệ thống cho một hộ gia đình xem điện năng theo thời gian thực, theo thiết bị, quy ra tiền theo bậc thang EVN, và hỏi trợ lý Wappi bằng tiếng Việt. Trong 10 slide nhóm đi theo thứ tự của đề: bài toán, kiến trúc, API, luồng nhiều bước, độ tin cậy với số đo thật, đối chiếu yêu cầu, rồi demo một lệnh và kịch bản lỗi. Mỗi thành viên sẽ giải thích phần mình phụ trách ở phần vấn đáp.\n" +
    "ĐIỀN TRƯỚC KHI BẢO VỆ: họ tên, MSSV, vai trò từng người, tên trường/khoa, giảng viên.\n" +
    "CÂU HỎI CÓ THỂ GẶP: Ai làm phần nào? Trả lời theo bảng phân công giải thích trong báo cáo (xác thực Keycloak và xóa tài khoản; ghi số đo, hóa đơn, worker; Wappi, agent Text2SQL, Docker). Có dùng AI không? Có: Claude Code viết phần lớn mã và tài liệu theo yêu cầu, nhóm chọn kiến trúc, đặt quy tắc, xem xét và nghiệm thu; đã khai báo trong báo cáo."
  );
}

// ---------- 2. Problem + rules ----------
{
  const s = slide("Hóa đơn đến muộn; WattPrint cho thấy thiết bị nào tốn điện trước đó",
    "LỜI DẪN (1,5 phút). Hộ gia đình Việt Nam trả điện theo biểu giá bậc thang: dùng càng nhiều, mỗi kWh càng đắt, nhưng hóa đơn chỉ là một con số cuối kỳ. WattPrint giải bốn việc: biết đang dùng bao nhiêu (số đo vào TimescaleDB, đẩy qua SSE), biết thiết bị nào dùng bao nhiêu (NILM, tách điện năng từ công tơ tổng), biết hóa đơn cuối kỳ và khi nào bất thường (worker insight), và hỏi Wappi bằng lời. Nguyên tắc: con số do SQL và mã tính, mô hình ngôn ngữ chỉ lập kế hoạch và diễn đạt. Về quy tắc nghiệp vụ: hệ thống có 9 nhóm R1 đến R9, mỗi nhóm trả mã lỗi riêng; slide chỉ chiếu 6, còn R4 (nhà demo không xóa lịch sử), R8 (tài khoản thật không chuyển sang xem nhà demo), R9 (đồng ý trước khi gửi dữ liệu ra AI, mặc định tắt cờ CONSENT_ENFORCED).\n" +
    "PHẠM VI THẬT (nói thẳng nếu bị hỏi): không có endpoint tạo nhà hay nhận số đo thật; nguồn số đo duy nhất là tiến trình replay phát lại bộ dữ liệu REFIT mỗi 5 giây cho 3 nhà demo. Ứng dụng di động mới là khung.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Vì sao mỗi người chỉ một nhà (R1)? A: Số đo thuộc một hộ; cho một người thuộc nhiều nhà thì mọi truy vấn phải chọn nhà và dễ lộ chéo dữ liệu; ràng buộc nằm ở cơ sở dữ liệu (uq_home_member_user_id) nên hai tab trình duyệt không vượt được. Q: Vì sao mức daily không xem số liệu mịn (R3)? A: Số liệu theo giờ, theo phút cho biết giờ ngủ hoặc vắng nhà; chủ nhà chọn mức cho từng thành viên. Q: Vì sao giới hạn khách demo (R7)? A: Mỗi khách là một tài khoản Keycloak thật; không giới hạn thì endpoint công khai làm đầy danh bạ danh tính.");
  card(s, 0.6, 1.75, 4.5, 5.0);
  T(s, "Bốn việc WattPrint làm", { x: 0.85, y: 1.95, w: 4.0, h: 0.4, fontFace: HEAD, fontSize: 22, bold: true, color: LINK });
  ["Đang dùng bao nhiêu điện, ngay lúc này", "Thiết bị nào dùng bao nhiêu (NILM)", "Hóa đơn bậc thang cuối kỳ, cảnh báo", "Hỏi Wappi bằng tiếng Việt"].forEach((t, i) => {
    const y = 2.6 + i * 1.0;
    s.addShape(pres.ShapeType.ellipse, { x: 0.85, y, w: 0.5, h: 0.5, fill: { color: LINK }, line: { color: LINK, width: 0 } });
    T(s, String(i + 1), { x: 0.85, y, w: 0.5, h: 0.5, fontSize: 20, bold: true, color: WHITE, align: "center", valign: "middle" });
    T(s, t, { x: 1.55, y: y - 0.1, w: 3.4, h: 0.75, fontSize: 20, valign: "middle" });
  });
  T(s, "6 trong 9 quy tắc nghiệp vụ (R1 đến R9), mỗi quy tắc một mã lỗi riêng", { x: 5.5, y: 1.75, w: 7.2, h: 0.4, fontSize: 18, color: MUTED });
  const rows = [
    ["R1", "Mỗi người chỉ thuộc một nhà", "409"],
    ["R2", "Người xem chỉ đọc, không ghi", "403"],
    ["R3", "Mức daily không xem số liệu mịn hơn ngày", "403"],
    ["R5", "Mã mời sống 7 ngày, tối đa 10 lần thử trong 15 phút", "404 · 429"],
    ["R6", "Chủ nhà còn thành viên thì không xóa tài khoản", "409"],
    ["R7", "Khách demo sống 24 giờ, tối đa 500 khách", "503 · 429"],
  ].map(([a, b, c]) => [cell(a, { bold: true, color: ACC }), cell(b), cell(c, { fontFace: MONO, align: "center" })]);
  s.addTable([[hdr("#"), hdr("Quy tắc"), hdr("HTTP", "center")], ...rows], tblOpts(5.5, 2.25, 7.2, [0.7, 4.8, 1.7]));
}

// ---------- 3. Architecture ----------
{
  const s = slide("Một api, ba worker, một database, một agent tách riêng",
    "LỜI DẪN (1,5 phút). Đây là sơ đồ một trang của hệ thống đang chạy ngày 02/12/2026. Ba điều cần nhìn. Một: web Next.js và ứng dụng Expo đăng nhập thẳng với Keycloak rồi gọi thẳng api FastAPI, chưa có cổng ở giữa; khung nét đứt Envoy là phương án chưa triển khai. Hai: bốn tiến trình backend (api, replay, insight, nilm) cùng đọc ghi một TimescaleDB; giao tiếp giữa chúng đi qua bảng và điểm kiểm (checkpoint), không có hàng đợi. Ba: chỉ agent Text2SQL tách hẳn mã nguồn, dữ liệu (Postgres 17 và Qdrant riêng) và vòng đời; api gọi nó bằng token phạm vi 5 phút và nó chỉ đọc qua view copilot_ro.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Đây có phải microservices không? A: Không đúng nghĩa. Backend là modular monolith cộng worker; có hai khối tách hẳn là backend và agent. Nhóm không tự xếp yêu cầu số 2 là đạt (xem slide 8). Q: Vì sao không có gateway? A: Chưa làm; mỗi client gọi thẳng api, api tự kiểm JWT. Envoy là đề xuất ở slide 8. Q: Giao tiếp đồng bộ hay bất đồng bộ? A: Phần lớn đồng bộ qua HTTP và SQL; bất đồng bộ duy nhất là qua dữ liệu (nilm ghi ước lượng, insight đọc ở lượt chạy sau).");
  const G = INK, L = LINK, H = MUTED;
  node(s, 0.6, 1.65, 3.0, 0.8, "Web Next.js");
  node(s, 5.15, 1.65, 3.0, 0.8, "Keycloak");
  node(s, 9.75, 1.65, 3.0, 0.8, "App Expo");
  arrow(s, 3.6, 2.05, 5.15, 2.05, L); lab(s, "đăng nhập", 3.6, 1.68, 1.55);
  arrow(s, 9.75, 2.05, 8.15, 2.05, L); lab(s, "đăng nhập", 8.15, 1.68, 1.6);
  node(s, 5.15, 3.1, 3.0, 0.9, "api FastAPI", { fill: "F8E9E4", line: ACC });
  arrow(s, 6.65, 3.1, 6.65, 2.45, L); lab(s, "JWKS", 6.75, 2.6, 1.0, { align: "left" });
  arrow(s, 1.6, 2.45, 1.6, 3.35, L, { noHead: true }); arrow(s, 1.6, 3.35, 5.15, 3.35, L); lab(s, "REST, SSE", 2.3, 3.0, 1.9);
  arrow(s, 11.75, 2.45, 11.75, 3.35, L, { noHead: true }); arrow(s, 11.75, 3.35, 8.15, 3.35, L); lab(s, "REST", 9.0, 3.0, 1.0);
  node(s, 0.6, 4.65, 3.0, 0.8, "agent Text2SQL");
  arrow(s, 5.15, 3.8, 2.1, 3.8, L, { noHead: true }); arrow(s, 2.1, 3.8, 2.1, 4.65, L); lab(s, "token phạm vi", 2.25, 3.82, 2.6, { align: "left" });
  node(s, 5.15, 4.65, 3.0, 0.8, "TimescaleDB", { fill: "E9EBF0", line: H });
  arrow(s, 6.65, 4.0, 6.65, 4.65, G); lab(s, "SQL", 6.75, 4.1, 0.8, { align: "left" });
  arrow(s, 3.6, 5.05, 5.15, 5.05, G); lab(s, "copilot_ro", 3.55, 4.68, 1.65);
  node(s, 9.75, 4.65, 3.0, 0.8, "Dịch vụ ngoài", { fill: "E9EBF0", line: H });
  arrow(s, 8.15, 3.8, 10.75, 3.8, L, { noHead: true }); arrow(s, 10.75, 3.8, 10.75, 4.65, L); lab(s, "HTTPS", 8.3, 3.82, 1.5);
  node(s, 5.15, 6.0, 3.0, 0.8, "replay, insight, nilm", { fill: "E9EBF0", line: H, size: 18 });
  arrow(s, 6.65, 6.0, 6.65, 5.45, G); lab(s, "SQL", 6.75, 5.6, 0.8, { align: "left" });
  node(s, 9.75, 6.0, 3.0, 0.8, "Envoy: đề xuất", { line: ACC, color: ACC, dash: "dash", size: 18 });
  T(s, "Xanh: HTTP · Xám: SQL", { x: 0.6, y: 6.2, w: 4.4, h: 0.6, fontSize: 16, color: MUTED });
}

// ---------- 4. Service-data table ----------
{
  const s = slide("Chia theo nhịp chạy và rủi ro, không mỗi mô-đun một service",
    "LỜI DẪN (1,5 phút). Bảng này là service, dữ liệu, trách nhiệm. Nói thẳng: backend là một ứng dụng FastAPI chia 9 mô-đun (modular monolith); replay, insight, nilm là ba tiến trình dùng chung ảnh Docker với api (nilm thêm torch) và chung một TimescaleDB. Hai khối tách hẳn mã và dữ liệu là backend và agent Text2SQL; Keycloak là hạ tầng có sẵn với keycloak-db riêng. Lý do chia: tách worker khỏi api để một lượt tính hóa đơn hay NILM không làm chậm người dùng và mỗi tiến trình khởi động lại độc lập; tách nilm vì cần torch; tách replay để khởi động lại api không làm ngừng số đo; tách Text2SQL vì SQL do mô hình sinh là rủi ro lớn nhất. Đánh đổi: một database chung cho phép nối chuỗi thời gian với dữ liệu quan hệ bằng SQL và một nơi sao lưu, nhưng vi phạm chữ của đề 'mỗi service có dữ liệu riêng'; đổi schema ảnh hưởng cả ba tiến trình. Đề cho nhóm ba người yêu cầu ba service nghiệp vụ; nhóm ghi trạng thái Một phần.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Sao không tách năm service năm database? A: Với ba sinh viên và dữ liệu chuỗi thời gian cần nối với dữ liệu quan hệ, cách đó tăng chi phí vận hành và độ trễ mà không giải quyết vấn đề đo được; các đường cắt tự nhiên đã có sẵn (ranh giới api.py của mô-đun, worker chỉ giao tiếp qua bảng) và kiểm bằng scripts/check_boundaries.py trong CI. Q: Hai worker ghi trùng thì sao? A: Khóa advisory theo tên tác vụ (insight) và theo nhà (nilm), replay có khóa trong database. Q: Vì sao Keycloak thay vì tự viết đăng nhập? A: Mật khẩu, Google, quên mật khẩu, xoay vòng refresh token đã có sẵn; nhóm chỉ kiểm token.");
  const rows = [
    ["api", "ghi, đọc TimescaleDB", "REST, JWT, chat Wappi"],
    ["replay", "tb_reading", "phát lại số đo mỗi 5 giây"],
    ["insight", "hóa đơn, cảnh báo", "11 tác vụ định kỳ"],
    ["nilm", "ước lượng theo thiết bị", "tách điện năng mỗi 60 giây"],
    ["agent Text2SQL", "Postgres 17 + Qdrant riêng", "sinh và chạy SQL chỉ đọc"],
    ["Keycloak", "keycloak-db riêng", "danh tính, token"],
  ].map(([a, b, c]) => [cell(a, { bold: true }), cell(b), cell(c)]);
  s.addTable([[hdr("Thành phần"), hdr("Dữ liệu"), hdr("Trách nhiệm")], ...rows], tblOpts(0.6, 1.75, 8.3, [2.2, 3.0, 3.1]));
  card(s, 9.3, 1.75, 3.45, 2.35, { fill: { color: "E9F3EC" }, line: { color: OK, width: 1 } });
  T(s, "Được", { x: 9.5, y: 1.9, w: 3.1, h: 0.4, fontFace: HEAD, fontSize: 20, bold: true, color: OK });
  T(s, "Nối chuỗi thời gian với dữ liệu quan hệ bằng SQL, một nơi sao lưu", { x: 9.5, y: 2.35, w: 3.05, h: 1.65, fontSize: 18 });
  card(s, 9.3, 4.3, 3.45, 2.55, { fill: { color: "F8E9E4" }, line: { color: ACC, width: 1 } });
  T(s, "Mất", { x: 9.5, y: 4.45, w: 3.1, h: 0.4, fontFace: HEAD, fontSize: 20, bold: true, color: ACC });
  T(s, "Chung một database: đổi schema ảnh hưởng 3 tiến trình. Đề cần 3 service riêng: Một phần", { x: 9.5, y: 4.9, w: 3.05, h: 1.9, fontSize: 18 });
}

// ---------- 5. API ----------
{
  const s = slide("API REST nhất quán; Postman 14/14 đạt trên hệ thống đang chạy",
    "LỜI DẪN (1,5 phút). api có 57 route trong 9 nhóm và 2 luồng SSE; agent Text2SQL có 97 route. Mọi route dưới /api/v1, JSON, UUID, thời gian ISO UTC, token Bearer; chỉ bốn route công khai. Tạo mới trả 201, sửa và xóa không thân trả 204, đầu vào sai trả 422. Lỗi nghiệp vụ có dạng {detail, code} với 43 mã lỗi có tên, chia bốn họ: đầu vào, danh tính và quyền, không có hoặc xung đột, giới hạn tốc độ, hạ tầng 503. Nguyên tắc: lỗi người dùng không bao giờ là 5xx, lỗi hạ tầng không bao giờ là 4xx. Hai tệp OpenAPI xuất từ /openapi.json nằm ở docs/course/soa/api/. Bộ Postman 14 request (6 thành công, 1 lỗi xác thực, 5 lỗi nghiệp vụ, 2 lỗi đầu vào) chạy bằng newman ngày 02/12/2026: 14 request, 28 assertion, 0 thất bại, 1530 ms, trung bình 26 ms; chậm nhất 196 ms là request tạo khách vì phải tạo tài khoản Keycloak.\n" +
    "NÓI THẲNG: hợp đồng OpenAPI mới khai 200, 201, 204, 422, chưa khai các 4xx nghiệp vụ; hệ thống không bao giờ trả 504 (timeout cũng thành 503); tệp OpenAPI và Postman đã có trong repo; Postman chưa chạy trong CI.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Endpoint nào thể hiện quy tắc nghiệp vụ? A: Ví dụ PATCH /homes/current của khách demo trả 403 home_read_only (R2), POST /homes/invites/accept khi đã có nhà 409 already_has_home (R1), DELETE /users/me khi còn thành viên 409 home_has_members (R6). Q: Tại sao 403 guest_cannot_join thay vì 404 invite_invalid ở Postman? A: Hệ thống kiểm tài khoản khách trước kiểm mã mời; nhóm đã sửa bảng theo kết quả thực. Q: POST /demo/homes/{key}/view có REST không? A: Là hành động chứ không tạo tài nguyên; thiết kế thuần REST hơn là PUT trạng thái nhà đang xem.");
  const stats = [["57", "route api"], ["97", "route agent"], ["43", "mã lỗi có tên"]];
  stats.forEach(([n, l], i) => {
    const x = 0.6 + i * 2.15;
    card(s, x, 1.75, 2.0, 1.5);
    T(s, n, { x, y: 1.85, w: 2.0, h: 0.8, fontFace: HEAD, fontSize: 40, bold: true, color: LINK, align: "center" });
    T(s, l, { x, y: 2.65, w: 2.0, h: 0.45, fontSize: 18, color: MUTED, align: "center" });
  });
  T(s, "2 tệp OpenAPI: api và agent, xuất từ /openapi.json", { x: 0.6, y: 3.5, w: 6.3, h: 0.7, fontSize: 20 });
  s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 4.4, w: 6.3, h: 1.45, rectRadius: 0.08, fill: { color: INK }, line: { color: INK, width: 0 } });
  T(s, '{"detail": "...",\n "code": "demo_forbidden"}', { x: 0.85, y: 4.55, w: 5.9, h: 1.15, fontFace: MONO, fontSize: 20, color: WHITE, valign: "middle" });
  T(s, "Lỗi nghiệp vụ là 4xx, lỗi hạ tầng là 503. Hệ thống chưa bao giờ trả 504.", { x: 0.6, y: 6.0, w: 6.3, h: 0.8, fontSize: 18, color: MUTED });
  s.addShape(pres.ShapeType.roundRect, { x: 7.3, y: 1.75, w: 5.45, h: 5.05, rectRadius: 0.08, fill: { color: INK }, line: { color: INK, width: 0 } });
  T(s, "14/14", { x: 7.3, y: 1.85, w: 5.45, h: 1.3, fontFace: HEAD, fontSize: 72, bold: true, color: "FFB89E", align: "center" });
  T(s, "request Postman đạt · 28 assertion · 0 lỗi · 1530 ms", { x: 7.6, y: 3.15, w: 4.85, h: 0.8, fontSize: 20, color: WHITE, align: "center" });
  const errs = ["403 demo_forbidden", "403 home_read_only", "403 guest_cannot_join", "404 demo_home_not_found", "422 thiếu question"];
  errs.forEach((e, i) => T(s, e, { x: 7.9, y: 4.1 + i * 0.5, w: 4.6, h: 0.45, fontFace: MONO, fontSize: 18, color: "DCE3F2" }));
}

// ---------- 6. Multi-step flow ----------
{
  const s = slide("Xóa tài khoản qua hai service: dữ liệu trước, Keycloak sau, lỗi thì gọi lại được",
    "LỜI DẪN (2 phút). Luồng xóa tài khoản (DELETE /users/me) chạm hai kho dữ liệu: TimescaleDB và Keycloak, không có giao dịch phân tán giữa chúng nên thứ tự là quyết định thiết kế. Các trạng thái: S0 chưa cấu hình secret thì 503 ngay; S1 chủ nhà còn người khác thì 409 home_has_members, chưa xóa gì; S2 xóa dữ liệu cục bộ trong một giao dịch rồi Keycloak trả 204 hoặc 404 thì 204; S3 dữ liệu đã xóa nhưng Keycloak lỗi hoặc quá 10 giây thì 503 account_delete_unavailable. Vì sao dữ liệu trước: nếu xóa Keycloak trước rồi bước sau hỏng thì dữ liệu cá nhân còn lại sau một tài khoản không đăng nhập được nữa để yêu cầu xóa lại; thứ tự đã chọn đặt rủi ro ở phía ít hại hơn, một tài khoản trống còn đăng nhập được. S3 đóng vai trò trạng thái chờ (PENDING) của đề: client biết (503) và gọi lại được; hệ thống không lưu cột trạng thái, suy ra từ việc dòng tb_users đã mất mà Keycloak còn.\n" +
    "SỐ ĐO THẬT (K4, 02/12/2026, tài khoản khách dùng một lần): đối chứng Keycloak khỏe 204 sau 0,165 s; Keycloak bị pause: 503 account_delete_unavailable sau 10,019 s, tb_users và tb_home_member còn 0 dòng, user Keycloak còn; unpause rồi gọi lại cùng token: 204 sau 0,073 s.\n" +
    "LUỒNG THỨ HAI CÓ HOÀN TÁC: tạo khách demo (api và Keycloak): tạo user Keycloak, rồi hồ sơ và gắn nhà; bất kỳ lỗi nào ở bước sau thì xóa user Keycloak vừa tạo (demo.py:255), việc cuối tạo là việc đầu bị xóa. Kẽ hở: nếu hồ sơ chưa tạo mà phép xóa hoàn tác cũng lỗi thì tài khoản Keycloak mồ côi, chưa có cách dọn riêng.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Sao không dùng saga hay giao dịch phân tán? A: Hai kho khác công nghệ, không có 2PC; chọn thứ tự an toàn và thao tác gọi lại được. Q: Gọi lại có an toàn không? A: Có, Keycloak trả 404 với user đã xóa cũng được coi là thành công; nhưng chưa có khóa idempotency tổng quát cho các lời gọi ghi khác. Q: Sao timeout 10 giây? A: Keycloak quản trị đặt 10 giây cho tạo khách và xóa tài khoản; đo được 10,019 s.");
  const xs = { web: 1.3, api: 3.7, db: 6.0, kc: 8.2 };
  [["web", "Web"], ["api", "api"], ["db", "TimescaleDB"], ["kc", "Keycloak"]].forEach(([k, t]) => {
    node(s, xs[k] - 0.85, 1.65, 1.7, 0.5, t, { size: 18, fill: k === "api" ? "F8E9E4" : WHITE, line: k === "api" ? ACC : INK });
    arrow(s, xs[k], 2.15, xs[k], 5.95, "9AA3B8", { noHead: true, dash: "dash" });
  });
  arrow(s, xs.web, 2.75, xs.api, 2.75, LINK); lab(s, "DELETE /users/me", 0.6, 2.38, 3.7, { fontSize: 16 });
  arrow(s, xs.api, 3.3, xs.web, 3.3, ACC, { dash: "dash" }); lab(s, "409 nếu còn thành viên", 1.0, 2.93, 3.4, { fontSize: 16 });
  arrow(s, xs.api, 3.95, xs.db, 3.95, G2()); lab(s, "xóa dữ liệu, commit", 3.5, 3.58, 2.8, { fontSize: 16 });
  arrow(s, xs.api, 4.5, xs.kc, 4.5, LINK); lab(s, "xóa user, timeout 10 s", 3.9, 4.13, 4.3, { fontSize: 16 });
  arrow(s, xs.kc, 5.0, xs.api, 5.0, LINK, { dash: "dash" }); lab(s, "204", 5.0, 4.63, 1.8, { fontSize: 16 });
  arrow(s, xs.api, 5.5, xs.web, 5.5, LINK, { dash: "dash" }); lab(s, "204", 1.3, 5.13, 2.4, { fontSize: 16 });
  card(s, 0.6, 6.0, 8.3, 0.85, { fill: { color: "F8E9E4" }, line: { color: ACC, width: 1 } });
  T(s, "Keycloak lỗi hoặc quá 10 s: dữ liệu đã xóa, api trả 503 account_delete_unavailable, gọi lại được", { x: 0.8, y: 6.0, w: 7.9, h: 0.85, fontSize: 18, valign: "middle" });
  card(s, 9.2, 1.7, 3.55, 5.1);
  T(s, "Đo thật (K4)", { x: 9.4, y: 1.85, w: 3.2, h: 0.4, fontFace: HEAD, fontSize: 20, bold: true, color: LINK });
  [["503", "sau 10,019 s khi Keycloak treo"], ["0 dòng", "dữ liệu cục bộ đã xóa"], ["204", "gọi lại sau 0,073 s"]].forEach(([n, l], i) => {
    const y = 2.4 + i * 1.45;
    T(s, n, { x: 9.4, y, w: 3.2, h: 0.65, fontFace: HEAD, fontSize: 34, bold: true, color: i === 0 ? ACC : OK });
    T(s, l, { x: 9.4, y: y + 0.65, w: 3.2, h: 0.65, fontSize: 18, color: INK });
  });
}

// ---------- 7. Reliability ----------
{
  const s = slide("Sáu kịch bản lỗi đã đo: hai chỗ lệch dự kiến",
    "LỜI DẪN (2 phút). Sáu kịch bản đo ngày 02/12/2026 trên stack đang chạy, đo bằng curl; số thô ở docs/course/soa/api/fault-results.md. Nói từng dòng ngắn. K1 dừng agent Text2SQL: 5 lượt chat đều 200 và kết thúc bằng done; query_data ok=false sau 14 đến 19 ms; mô hình giải thích bằng lời; energy/overview trung vị 0,021 s so với 0,019 s trước đó. LƯU Ý: agent chưa đăng ký kết nối cơ sở dữ liệu trên máy đo nên query_data đã lỗi ngay cả trước khi dừng; K1 chỉ chứng minh phần thay đổi, không đo một câu query_data thành công. K2 pause agent: query_data 120,016 s đúng timeout 120 giây, cả lượt chat 127,1 s mã 200; trong lúc chờ energy/overview 21 mẫu đều 200, lớn nhất 0,038 s. K3 dừng Keycloak: token đã dùng và token chưa từng gửi tới api đều 200 (20 mẫu mỗi loại) vì khóa ký nằm trong bộ nhớ đệm JWKS 3600 giây; tạo khách 503 sau 3,87 đến 4,02 s; token giả ép lấy lại khóa cũng 503; Keycloak hồi phục sau 9,6 s. K4 như slide 6. K5 khóa LLM sai (api riêng, không đổi stack): 8 lượt trên 8 đều mã 200 kèm sự kiện error copilot_unavailable sau 0,12 đến 0,47 s, không lượt nào 503. K6 dừng TimescaleDB 50 giây: mọi route 500 sau khoảng 3,9 s, kể cả /health; SSE đóng im lặng; api tự hồi phục sau 1,3 s không cần khởi động lại; ba worker thoát và được restart unless-stopped đưa lên lại.\n" +
    "HAI CHỖ LỆCH DỰ KIẾN (nói chủ động): K5 dự kiến 503 và các lượt sau nhanh hơn nhờ trạng thái nghỉ 60 giây; thực tế 200 kèm sự kiện error và vẫn gọi lại LLM vì chỉ có một provider. K6 dự kiến chưa biết; thực tế 500 thân văn bản, không phải 503 có code. Hướng sửa ở slide 10.\n" +
    "CHƯA ĐO: OpenWeather, Telegram, SMTP, và dừng replay, insight, nilm; chỉ có kiểm thử đơn vị hoặc dự kiến theo mã.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Sao không có retry? A: Hầu hết lời gọi nằm trong yêu cầu người dùng đang chờ và các lời gọi ghi chưa có khóa idempotency; đây là hạn chế đã ghi (L3). Q: Circuit breaker có không? A: Một phần: provider LLM lỗi cứng nghỉ 60 giây, trạng thái theo từng tiến trình, không có nửa mở; không có bulkhead. Q: Vì sao Text2SQL lỗi mà chat vẫn 200? A: Công cụ bắt lỗi mạng và trả kết quả lỗi cho mô hình để giải thích; nhược điểm là client không biết dịch vụ phía sau hỏng.");
  const R = (t) => cell(t, { fontSize: 18 });
  const rows = [
    ["K1", "Dừng agent Text2SQL", "chat 200 ×5, query_data lỗi sau 14 đến 19 ms; overview 0,021 s", ["Đúng", OK]],
    ["K2", "Treo agent (pause)", "query_data 120,016 s = timeout 120 s; overview tối đa 0,038 s", ["Đúng", OK]],
    ["K3", "Dừng Keycloak", "token đã có khóa: 200 ×20; tạo khách 503 sau 3,9 s; hồi phục 9,6 s", ["Một phần", PART]],
    ["K4", "Keycloak treo khi xóa tài khoản", "503 sau 10,019 s; gọi lại 204 sau 0,073 s", ["Đúng", OK]],
    ["K5", "Khóa LLM sai", "200 + sự kiện error sau 0,13 s; không có 503, vẫn gọi lại LLM", ["Lệch", NO]],
    ["K6", "Dừng TimescaleDB 50 s", "500 sau 3,9 s; api tự hồi phục sau 1,3 s; 3 worker restart", ["Lệch", NO]],
  ].map(([a, b, c, [d, col]]) => [cell(a, { bold: true, color: ACC }), R(b), R(c), cell(d, { bold: true, color: col, align: "center" })]);
  s.addTable([[hdr("#"), hdr("Lỗi gây ra"), hdr("Kết quả đo (02/12/2026)"), hdr("So với dự kiến", "center")], ...rows], tblOpts(0.6, 1.6, 12.15, [0.7, 3.2, 6.35, 1.9]));
  T(s, "Chưa đo: OpenWeather, Telegram, SMTP; dừng replay, insight, nilm. K1 đo khi agent chưa đăng ký kết nối cơ sở dữ liệu.", { x: 0.6, y: 6.2, w: 12.15, h: 0.6, fontSize: 18, color: MUTED });
}

// ---------- 8. Requirements status ----------
{
  const s = slide("Đối chiếu đề: 3 Có, 4 Một phần, 1 Chưa; Envoy là cách sửa gốc",
    "LỜI DẪN (1,5 phút). Trạng thái dựa trên chữ của đề, không dựa trên ý định. Bắt buộc: #1 nghiệp vụ Có; #2 phân rã service Một phần vì chỉ có hai khối tách hẳn mã và dữ liệu (backend và agent), đề cho nhóm ba người cần ba; #3 REST và OpenAPI Một phần vì hợp đồng chưa khai 4xx nghiệp vụ nhưng đã có hai tệp OpenAPI; #4 API Gateway Chưa; #5 giao tiếp tin cậy Một phần: có timeout, 503, địa chỉ từ biến môi trường, /health của api, nhưng không có retry, không bao giờ 504, agent không có /health; #6 luồng nhiều bước có hoàn tác Có (tạo khách demo, xóa tài khoản); #7 container Một phần vì cần hai lệnh compose up; #8 Postman và thử lỗi Có (14/14 và K1 đến K6). Điểm cộng: hàng đợi, JWT tại gateway Chưa; circuit breaker Một phần (nghỉ 60 giây); CI Một phần (web chạy test, backend chỉ chạy ruff và kiểm ranh giới).\n" +
    "ENVOY: đây là thiết kế, chưa triển khai, không có envoy.yaml. Gateway là điểm vào duy nhất, chỉ định tuyến và áp chính sách: jwt_authn kiểm RS256, iss, aud bằng JWKS Keycloak; local_ratelimit, riêng chat Wappi 20 tin mỗi phút; gắn x-request-id; ghi X-User-Id và X-User-Roles và xóa header do client gửi. Hoàn thành sẽ đóng #4 và điểm cộng JWT tại gateway. Nói thẳng: bảng định tuyến trong thiết kế giả định hệ thống tách thành các service /api/core, /api/insight...; hệ thống hiện chỉ có một tiền tố /api/v1 nên phải chỉnh lại khi làm thật.\n" +
    "LƯU Ý CHO NGƯỜI TRÌNH BÀY: bảng tóm tắt mục 6.1 trong báo cáo ghi #8 là Chưa trong khi bảng chi tiết mục 6.2 ghi Có; slide theo bảng chi tiết (đã có Postman 14/14 và 6 phép đo). Nên sửa báo cáo cho thống nhất trước ngày bảo vệ.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Vì sao không làm gateway luôn? A: Chưa kịp; thứ tự đề nghị: commit OpenAPI, Postman, số đo; rồi gateway; rồi gộp một lệnh; rồi retry và 504. Q: Gateway có chứa luật nghiệp vụ không? A: Không; chỉ định tuyến, kiểm JWT, giới hạn tốc độ, mã yêu cầu. Q: Chuyển JWT lên gateway thì service có tin header X-User-Id không? A: Theo thiết kế, Envoy xóa header X-User-Id do client gửi trước khi gán từ token đã kiểm.");
  const must = [["#1", "Nghiệp vụ, 5+ quy tắc", "Có", OK], ["#2", "3 service, dữ liệu riêng", "Một phần", PART], ["#3", "REST và OpenAPI", "Một phần", PART], ["#4", "API Gateway", "Chưa", NO], ["#5", "Timeout, retry, 503/504", "Một phần", PART], ["#6", "Luồng nhiều bước", "Có", OK], ["#7", "Một lệnh compose up", "Một phần", PART], ["#8", "Postman, thử lỗi", "Có", OK]];
  T(s, "Bắt buộc", { x: 0.6, y: 1.65, w: 5, h: 0.4, fontFace: HEAD, fontSize: 22, bold: true, color: LINK });
  must.forEach(([n, l, st, c], i) => {
    const y = 2.2 + i * 0.58;
    T(s, n, { x: 0.6, y, w: 0.6, h: 0.4, fontSize: 18, bold: true, color: ACC, valign: "middle" });
    T(s, l, { x: 1.2, y, w: 3.7, h: 0.4, fontSize: 18, valign: "middle" });
    chip(s, 4.95, y, 1.5, st, c);
  });
  T(s, "Điểm cộng", { x: 7.0, y: 1.65, w: 5, h: 0.4, fontFace: HEAD, fontSize: 22, bold: true, color: LINK });
  [["Hàng đợi, DLQ", "Chưa", NO], ["JWT tại gateway", "Chưa", NO], ["Circuit breaker", "Một phần", PART], ["CI chạy test", "Một phần", PART]].forEach(([l, st, c], i) => {
    const y = 2.2 + i * 0.58;
    T(s, l, { x: 7.0, y, w: 3.7, h: 0.4, fontSize: 18, valign: "middle" });
    chip(s, 11.25, y, 1.5, st, c);
  });
  card(s, 7.0, 4.65, 5.75, 2.2, { fill: { color: WHITE }, line: { color: ACC, width: 1.5, dashType: "dash" } });
  T(s, "Sửa gốc: Envoy (đề xuất, chưa triển khai)", { x: 7.2, y: 4.75, w: 5.4, h: 0.4, fontFace: HEAD, fontSize: 20, bold: true, color: ACC });
  T(s, "Một điểm vào, kiểm JWT bằng jwt_authn, chat Wappi 20 tin mỗi phút. Đóng #4 và JWT tại gateway.", { x: 7.2, y: 5.25, w: 5.4, h: 1.5, fontSize: 18 });
}

// ---------- 9. Demo ----------
{
  const s = slide("Demo 3 phút: khởi động, luồng chính, rồi tắt một service",
    "KỊCH BẢN DEMO (3 phút). Chuẩn bị trước (không tính giờ): tệp .env đã điền; Docker Desktop chạy; đã đăng ký kết nối cơ sở dữ liệu trong giao diện agent và đặt TEXT2SQL_CONNECTION_ID (bước 4 mục 5.2); đã chạy scripts/seed_demo_homes.py để có 3 nhà demo. Nói thẳng ngay: đề yêu cầu một lệnh; hệ thống hiện cần hai lệnh docker compose up -d vì agent Text2SQL là compose project riêng ở repo riêng (8 container backend, 5 container agent). Cách gộp là include: trong compose backend, chưa làm.\n" +
    "0:00 Khởi động: docker compose up -d trong wattprint-fastapi, rồi trong wattprint-agent; docker ps cho thấy container healthy; curl localhost:11093/api/v1/health trả {\"status\":\"ok\"}. (Nếu stack đã chạy sẵn thì chỉ cần cho xem docker ps và health.)\n" +
    "0:30 Luồng chính: POST /demo/homes/2/guest lấy token khách (Keycloak thật, sống 24 giờ); GET /energy/overview thấy live và today; trong dashboard hỏi Wappi một câu, mỗi lượt chat gọi LLM thật mất khoảng 7 đến 13 giây nên nói trong lúc chờ; có thể chạy newman cho thấy 14/14 trong khoảng 2 giây.\n" +
    "1:15 Lỗi 1: docker stop ai-agent-superset-standalone-backend-1; hỏi Wappi một câu cần dữ liệu SQL; chat vẫn 200 và trả lời bằng lời rằng dịch vụ SQL không phản hồi; đồng thời GET /energy/overview vẫn nhanh (khoảng 0,02 s). docker start để hồi phục (healthy sau khoảng 11,6 s).\n" +
    "1:50 Lỗi 2: docker stop wattprint-keycloak; gọi GET /users/me bằng token đã có: vẫn 200 vì khóa ký nằm trong bộ nhớ đệm; POST /demo/homes/2/guest: 503 demo_unavailable sau khoảng 3,9 s. docker start wattprint-keycloak; thực tế sau khoảng 9,6 s realm trả 200.\n" +
    "2:30 Kết: health OK, nêu số đo K1 đến K6 ở slide 7.\n" +
    "RỦI RO DEMO: LLM chậm hoặc OpenRouter hết hạn mức; Keycloak khởi động mất thời gian; nếu hết giờ thì bỏ lỗi 2 và chiếu bảng K3. Dự phòng: giữ sẵn ảnh chụp hoặc kết quả newman-run.txt và fault-results.md.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Sao cần hai lệnh? A: Agent là repo và compose riêng; cách gộp là include:, chưa làm, ghi ở yêu cầu #7. Q: Dữ liệu demo từ đâu? A: Bộ dữ liệu REFIT phát lại mỗi 5 giây bởi tiến trình replay cho 3 nhà demo, không phải công tơ thật. Q: Dừng Text2SQL thì Wappi còn trả lời gì? A: Các công cụ khác (hóa đơn, thiết bị, cảnh báo) vẫn chạy; chỉ query_data lỗi.");
  s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 1.7, w: 5.9, h: 2.75, rectRadius: 0.08, fill: { color: INK }, line: { color: INK, width: 0 } });
  T(s, "$ docker compose up -d\n  # wattprint-fastapi, 8 container\n$ docker compose up -d\n  # wattprint-agent, 5 container\n$ curl localhost:11093/api/v1/health", { x: 0.8, y: 1.8, w: 5.6, h: 2.55, fontFace: MONO, fontSize: 18, color: WHITE, valign: "middle", lineSpacingMultiple: 1.15 });
  card(s, 0.6, 4.65, 5.9, 2.2, { fill: { color: "FBF1DC" }, line: { color: PART, width: 1 } });
  T(s, "Đề cần một lệnh; hiện cần hai vì agent là compose riêng. Gộp bằng include: chưa làm. Trước demo: đăng ký kết nối agent, seed 3 nhà demo.", { x: 0.8, y: 4.8, w: 5.5, h: 1.95, fontSize: 18, valign: "middle" });
  const steps = [
    ["0:00", "Khởi động, kiểm health"],
    ["0:30", "Khách demo, energy/overview, hỏi Wappi"],
    ["1:15", "Lỗi 1: docker stop agent. Chat vẫn 200"],
    ["1:50", "Lỗi 2: docker stop Keycloak. Token cũ 200, tạo khách 503"],
    ["2:30", "docker start, health OK"],
  ];
  steps.forEach(([t, l], i) => {
    const y = 1.7 + i * 1.05;
    card(s, 6.9, y, 5.85, 0.9, i === 2 || i === 3 ? { fill: { color: "F8E9E4" }, line: { color: ACC, width: 1 } } : {});
    T(s, t, { x: 7.05, y, w: 0.95, h: 0.9, fontFace: MONO, fontSize: 18, bold: true, color: ACC, valign: "middle" });
    T(s, l, { x: 8.05, y, w: 4.6, h: 0.9, fontSize: 18, valign: "middle" });
  });
}

// ---------- 10. Limits / next ----------
{
  const s = slide("Giới hạn đã biết và việc làm tiếp theo",
    "LỜI DẪN (1 phút). Các hạn chế xếp theo ảnh hưởng tới yêu cầu của đề rồi tới rủi ro vận hành. Không có gateway (#4, JWT ở gateway): thêm service envoy vào compose theo thiết kế. Một database chung (#2): cắt database theo mô-đun, bỏ phép nối chéo giữa insight và api, chuyển thành gọi qua api.py; đây là thay đổi lớn, chỉ làm nếu thời gian cho phép. Không retry, không 504 (#5): thêm retry có giới hạn cho lời gọi đọc (JWKS, thời tiết), bắt timeout riêng đổi thành 504; chỉ retry lời gọi ghi sau khi có khóa idempotency. Hai lệnh (#7): include: agent vào compose backend. Mất database trả 500 thân văn bản (K6): bắt lỗi kết nối, trả 503 có code, rút ngắn thời gian chờ 3,9 s, gửi sự kiện error trước khi đóng SSE, bắt lỗi kết nối trong vòng worker. CI backend không chạy pytest: thêm job có service container TimescaleDB.\n" +
    "HẠN CHẾ KHÁC CẦN NÊU NẾU ĐƯỢC HỎI (theo báo cáo, mục 6.5): không có hàng đợi thông điệp; không tạo được nhà hay nhận số đo thật; khóa dịch vụ Text2SQL rỗng theo mặc định và phần lớn route quản trị của agent không có xác thực (theo audit, chưa kiểm lại); cờ CONSENT_ENFORCED và RETENTION_TIERS mặc định tắt; api và worker kết nối bằng tài khoản POSTGRES_USER không dùng role ít quyền; compose chạy api với --reload (cấu hình phát triển); web không đặt timeout khi gọi api; ứng dụng di động mới là khung.\n" +
    "THỨ TỰ ĐỀ NGHỊ: commit OpenAPI, Postman và số đo (không đổi mã), rồi gateway, rồi một lệnh, rồi retry và 504.\n" +
    "CÂU HỎI CÓ THỂ GẶP. Q: Nếu làm lại, nhóm đổi gì đầu tiên? A: Thêm gateway và chuyển bước kiểm JWT lên đó, rồi sửa phản hồi khi mất database. Q: Điều gì nhóm chưa kiểm? A: OpenWeather, Telegram, SMTP, dừng replay, insight, nilm chưa đo; L8 và L15 chưa kiểm lại; dashboard chưa kiểm bằng trình duyệt trong báo cáo. Q: Con số 1073 ca pytest? A: Số ca được thu thập ngày 02/12/2026; lần chạy đầy đủ ngày 02/12/2026: 1070 passed, 4 skipped, 20 deselected.");
  const rows = [
    ["Chưa có API gateway", "Envoy: một điểm vào, kiểm JWT"],
    ["Một database chung", "Cắt dữ liệu theo mô-đun"],
    ["Không retry, không bao giờ 504", "Retry lời gọi đọc; timeout thành 504"],
    ["Cần hai lệnh compose up", "include: agent vào compose backend"],
    ["Mất database: 500 thân văn bản, SSE đóng im lặng", "503 có code; gửi sự kiện error"],
    ["CI backend không chạy pytest", "Job có service container TimescaleDB"],
  ].map(([a, b]) => [cell(a, { fontSize: 20 }), cell(b, { bold: true, fontSize: 20 })]);
  s.addTable([[hdr("Hạn chế"), hdr("Việc tiếp theo")], ...rows], tblOpts(0.6, 1.6, 12.15, [6.0, 6.15]));
  T(s, "Cảm ơn thầy cô. Mời đặt câu hỏi.", { x: 0.6, y: 6.35, w: 12.15, h: 0.5, fontFace: HEAD, fontSize: 24, bold: true, color: LINK });
}

pres.writeFile({ fileName: OUT }).then(() => console.log("wrote", OUT));
