# 09. Công khai và landing

Khách chưa đăng nhập có thể xem giới thiệu WattPrint, trải nghiệm mẫu Wappi, đọc điều khoản và chính sách quyền riêng tư. `apps/web` phục vụ các trang công khai. `apps/dashboard` sở hữu đăng nhập, vào demo và các trang có phiên. Landing đưa khách tới đăng nhập theo ngôn ngữ đang xem. [Trang chính](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/page.tsx) · [URL Dashboard](../../../../wattprint-nextjs/apps/web/config/site.ts) · [Multi-zone](../../../../wattprint-nextjs/apps/web/next.config.ts)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc, trạng thái và lỗi | API | Màn |
|---|---|---|---|---|---|
| 09-NV-01 | Xem tính năng và FAQ | Khách | Landing giới thiệu cách tính tiền điện, cách hoạt động, sản phẩm, nghiên cứu và FAQ. Bảy tab hiển thị ảnh chụp dashboard của nhà demo, theo giao diện sáng hoặc tối. Ba số liệu nghiên cứu đều ghi nguồn. FAQ có sáu câu đóng mở được. Nội dung lấy từ bản dịch và ảnh trong app. [Landing](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/page.tsx) · [Tab](../../../../wattprint-nextjs/apps/web/components/landing/feature-section.tsx) · [Số liệu](../../../../wattprint-nextjs/apps/web/components/landing/proof-stats.tsx) · [FAQ](../../../../wattprint-nextjs/apps/web/components/landing/faq-section.tsx) | không có API nghiệp vụ | 09-MH-01 |
| 09-NV-02 | Thử Wappi công khai | Khách | Khách chọn một trong ba câu hỏi mẫu. Wappi hiện bước đọc trong 700 ms và bước tính trong 1.100 ms rồi trả lời. Câu trả lời là số liệu của một hộ trong bộ dữ liệu Plegma, lưu sẵn trong bản dịch. Khi khối hiện ít nhất một nửa và khách chưa hỏi, câu đầu tự chạy sau 1,2 giây. Chọn lại một câu sẽ phát lại. Trình đọc màn hình chỉ được thông báo sau khi khách tự chọn. [Trình diễn](../../../../wattprint-nextjs/apps/web/components/landing/wappi-band.tsx) · [Trạng thái](../../../../wattprint-nextjs/apps/web/components/landing/wappi-steps.ts) | không có API nghiệp vụ | 09-MH-01 |
| 09-NV-03 | Mở đăng nhập và demo | Khách | Nút ở header, hero, khối Wappi, khối kêu gọi và footer mở `/sign-in` hoặc `/en/sign-in` của Dashboard. Phiên demo được tạo ở Dashboard. Landing và Dashboard dùng chung một tên miền nhờ rewrite. [URL](../../../../wattprint-nextjs/apps/web/config/site.ts) · [Rewrite](../../../../wattprint-nextjs/apps/web/next.config.ts) · [Header](../../../../wattprint-nextjs/apps/web/components/site-header.tsx) · [Footer](../../../../wattprint-nextjs/apps/web/components/site-footer.tsx) | điều hướng sang Dashboard | 09-MH-01 đến 09-MH-03 |
| 09-NV-04 | Đổi ngôn ngữ và giao diện | Khách | Tiếng Việt là mặc định và không có tiền tố. Tiếng Anh nằm dưới `/en`. Chỉ URL quyết định ngôn ngữ. Đổi ngôn ngữ sẽ tải lại cùng trang và giữ query. Header có nút đổi giao diện và menu tới các mục landing, đăng nhập, trang pháp lý. [Locale](../../../../wattprint-nextjs/apps/web/i18n/routing.ts) · [Bộ đổi](../../../../wattprint-nextjs/apps/web/components/locale-switch.tsx) · [Menu](../../../../wattprint-nextjs/apps/web/components/card-nav.tsx) | không có API nghiệp vụ | 09-MH-01 đến 09-MH-03 |
| 09-NV-05 | Xem quyền riêng tư và điều khoản | Khách | Trang quyền riêng tư nêu bên kiểm soát, dữ liệu, bên nhận, căn cứ, cookie, lưu giữ, quyền, xóa tài khoản và trợ lý. Trang điều khoản nêu dịch vụ, tài khoản, hành vi bị cấm, ngôi nhà, trợ lý, trách nhiệm, chấm dứt và luật áp dụng. Cả hai ghi ngày 04/12/2026. [Quyền riêng tư](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/privacy/page.tsx) · [Điều khoản](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/terms/page.tsx) | không có API nghiệp vụ | 09-MH-02, 09-MH-03 |
| 09-NV-06 | Xử lý URL sai hoặc lỗi trang | Khách | URL không tồn tại hiện trang 404 có nút về landing. Lỗi khi dựng trang hiện nút thử lại và nút về landing. Lỗi ở layout gốc hiện trang lỗi tiếng Việt kèm một dòng tiếng Anh và nút thử lại. [404](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/not-found.tsx) · [Lỗi trang](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/error.tsx) · [Lỗi gốc](../../../../wattprint-nextjs/apps/web/app/global-error.tsx) | không có API nghiệp vụ | 09-MH-04, trạng thái lỗi |
| 09-NV-07 | Công bố metadata cho máy tìm kiếm | Robot tìm kiếm | Landing và trang pháp lý có canonical và hreflang. Landing có JSON-LD cho tổ chức, ứng dụng và FAQ. Các trang dùng chung ảnh Open Graph `/og.png` cỡ 1200x630. Sitemap liệt kê ba trang bằng `vi`, `en` và `x-default`. `lastModified` là ngày sửa cố định trong `LAST_EDITED`. Bản production thiếu `NEXT_PUBLIC_APP_URL` chặn crawl và trả sitemap rỗng. [SEO](../../../../wattprint-nextjs/apps/web/lib/seo.ts) · [JSON-LD](../../../../wattprint-nextjs/apps/web/components/landing/structured-data.tsx) · [Robots](../../../../wattprint-nextjs/apps/web/app/robots.ts) · [Sitemap](../../../../wattprint-nextjs/apps/web/app/sitemap.ts) | `GET /robots.txt`, `GET /sitemap.xml` | không có UI |
| 09-NV-08 | Giới hạn trang công khai bằng header bảo mật | Khách | Trang landing gửi CSP chỉ cho tải tài nguyên cùng nguồn. Trang không cho site khác nhúng. Landing không gọi API và không gửi form. [Cấu hình](../../../../wattprint-nextjs/apps/web/next.config.ts) | header HTTP | 09-MH-01 đến 09-MH-04 |

## API

0 decorator FastAPI và 0 `route.ts` trong `apps/web`. Next.js sinh 2 route metadata từ hai file bên dưới. Rewrite chỉ chuyển tiếp request sang Dashboard. [App](../../../../wattprint-nextjs/apps/web/app) · [Cấu hình](../../../../wattprint-nextjs/apps/web/next.config.ts)

| API metadata | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /robots.txt` | [robots.ts](../../../../wattprint-nextjs/apps/web/app/robots.ts) | Công khai | không có UI, robot tìm kiếm |
| `GET /sitemap.xml` | [sitemap.ts](../../../../wattprint-nextjs/apps/web/app/sitemap.ts) | Công khai | không có UI, robot tìm kiếm |

## Màn hình

4 `page.tsx`. Layout, trang 404 và trang lỗi không tính thành trang riêng.

| Mã | Route và file | Component chính | Hành động, trạng thái và thành phần con |
|---|---|---|---|
| 09-MH-01 | `/`, `/en`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/page.tsx) | `Hero`, `BillSplit`, `HowSteps`, `FeatureSection`, `ProofStats`, `WappiBand`, `ImpactLedger`, `FaqSection`, `CtaBand` | Điều hướng theo mục, đổi locale/chủ đề, chọn một trong 7 tab, mở FAQ, chạy thử Wappi và sang đăng nhập. Câu trả lời và số liệu demo có sẵn. |
| 09-MH-02 | `/privacy`, `/en/privacy`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/privacy/page.tsx) | `PrivacyPolicyPage`, `SiteHeader`, `SiteFooter` | Đọc chính sách và thông tin liên hệ. Đổi ngôn ngữ, chủ đề, vào menu chung. Nội dung dịch tĩnh. |
| 09-MH-03 | `/terms`, `/en/terms`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/terms/page.tsx) | `TermsOfServicePage`, `SiteHeader`, `SiteFooter` | Đọc điều khoản, danh sách các hành vi bị cấm và thông tin liên hệ. Đổi ngôn ngữ, chủ đề, vào menu chung. Nội dung dịch tĩnh. |
| 09-MH-04 | `/[...rest]`, `/en/[...rest]`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/%5B...rest%5D/page.tsx) · [404](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/not-found.tsx) | `CatchAll`, `NotFound` | Hiện thông báo đường dẫn không có, có liên kết về landing theo locale. |

Layout cấp bản dịch và giao diện sáng tối cho mọi trang. Header và footer gắn ở từng trang landing và pháp lý. [Layout](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/layout.tsx)

[Sơ đồ trạng thái bản thử Wappi](diagrams/thu-wappi.html)
