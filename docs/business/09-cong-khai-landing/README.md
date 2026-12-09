# 09. Công khai và landing

Khách chưa đăng nhập có thể xem giới thiệu WattPrint, trải nghiệm mẫu Wappi, đọc điều khoản và chính sách quyền riêng tư. `apps/web` phục vụ các trang công khai. `apps/dashboard` sở hữu đăng nhập, vào demo và các trang có phiên. Landing đưa khách tới đăng nhập theo ngôn ngữ đang xem. [Trang chính](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/page.tsx) · [URL Dashboard](../../../../wattprint-nextjs/apps/web/config/site.ts) · [Multi-zone](../../../../wattprint-nextjs/apps/web/next.config.ts)

## Nghiệp vụ

| Mã | Nghiệp vụ | Actor | Quy tắc, trạng thái và lỗi | API | Màn |
|---|---|---|---|---|---|
| 09-NV-01 | Xem tính năng và FAQ | Khách | Landing có phần chi phí, cách hoạt động, bảy tab ảnh chụp sản phẩm, số liệu mẫu, FAQ đóng/mở và nút thử demo. Dữ liệu lấy từ bản dịch và ảnh trong app. Một số khối có placeholder khi chờ dựng. [Landing](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/page.tsx) · [Tab](../../../../wattprint-nextjs/apps/web/components/landing/feature-section.tsx) · [FAQ](../../../../wattprint-nextjs/apps/web/components/landing/faq-section.tsx) | không có API nghiệp vụ | 09-MH-01 |
| 09-NV-02 | Thử Wappi công khai | Khách | Chọn một trong ba câu mẫu `costliest`, `bill`, `tier`. Khi bộ quan sát báo khối đi vào vùng nhìn và khách chưa hỏi, tự chạy câu đầu sau 1,2 giây. Bộ quan sát đặt ngưỡng 0,5, callback kiểm `isIntersecting`. Qua `reading` 700 ms rồi `working` 1.100 ms và hiện câu trả lời từ bản dịch. Chọn lại cùng câu sẽ phát lại. Chỉ thông báo động cho trình đọc màn hình sau khi khách tự chọn. [Trình diễn](../../../../wattprint-nextjs/apps/web/components/landing/wappi-band.tsx) · [Trạng thái](../../../../wattprint-nextjs/apps/web/components/landing/wappi-steps.ts) | không có API nghiệp vụ | 09-MH-01 |
| 09-NV-03 | Mở đăng nhập và demo | Khách | Nút demo ở header, hero, Wappi và CTA đưa sang `/sign-in` hoặc `/en/sign-in`, dùng `NEXT_PUBLIC_DASHBOARD_URL`. Với multi-zone, cấu hình rewrite các đường dẫn Dashboard và tài nguyên tương ứng. Việc tạo phiên demo diễn ra ở Dashboard. [URL](../../../../wattprint-nextjs/apps/web/config/site.ts) · [Rewrite](../../../../wattprint-nextjs/apps/web/next.config.ts) · [Header](../../../../wattprint-nextjs/apps/web/components/site-header.tsx) | Điều hướng sang Dashboard | 09-MH-01 đến 09-MH-03 |
| 09-NV-04 | Đổi ngôn ngữ và giao diện | Khách | URL chọn tiếng Việt mặc định không tiền tố hoặc tiếng Anh dưới `/en`. Không tự đoán ngôn ngữ. Đổi ngôn ngữ tải lại trang cùng đường dẫn theo locale và giữ query. Header có menu chủ đề và liên kết tới mục landing, đăng nhập và pháp lý. [Locale](../../../../wattprint-nextjs/apps/web/i18n/routing.ts) · [Bộ đổi](../../../../wattprint-nextjs/apps/web/components/locale-switch.tsx) · [Layout](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/layout.tsx) · [Menu](../../../../wattprint-nextjs/apps/web/components/card-nav.tsx) | không có API nghiệp vụ | 09-MH-01 đến 09-MH-03 |
| 09-NV-05 | Xem quyền riêng tư và điều khoản | Khách | Văn bản theo ngôn ngữ URL. Trang quyền riêng tư trình bày bên kiểm soát, mục đích, dữ liệu, lưu giữ, chia sẻ và quyền. Điều khoản trình bày tài khoản, cách sử dụng, hộ, trợ lý, trách nhiệm và chấm dứt. Hai trang dùng chung header và footer. [Quyền riêng tư](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/privacy/page.tsx) · [Điều khoản](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/terms/page.tsx) | không có API nghiệp vụ | 09-MH-02, 09-MH-03 |
| 09-NV-06 | Trở về khi URL sai hoặc lỗi trang | Khách | Catch-all gọi `notFound()`. Màn 404 có nút về landing theo ngôn ngữ. Khi dựng trang lỗi, error boundary hiện nút thử lại và về landing. [Catch-all](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/%5B...rest%5D/page.tsx) · [404](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/not-found.tsx) · [Error](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/error.tsx) | không có API nghiệp vụ | 09-MH-04, trạng thái lỗi trang |
| 09-NV-07 | Công bố metadata cho máy tìm kiếm | Robot tìm kiếm | Landing và trang pháp lý có canonical, hreflang và Open Graph. Landing dựng JSON-LD. Mọi trang dùng chung ảnh Open Graph `/og.png` 1200x630. Sitemap liệt kê ba trang cùng alternate `vi`, `en`, `x-default`, `lastModified` là ngày sửa thật cố định trong `LAST_EDITED` (không đổi theo mỗi request, để robot không bỏ qua). Production thiếu `NEXT_PUBLIC_APP_URL` chặn crawl và trả sitemap rỗng. [SEO](../../../../wattprint-nextjs/apps/web/lib/seo.ts) · [JSON-LD](../../../../wattprint-nextjs/apps/web/components/landing/structured-data.tsx) · [Robots](../../../../wattprint-nextjs/apps/web/app/robots.ts) · [Sitemap](../../../../wattprint-nextjs/apps/web/app/sitemap.ts) | `GET /robots.txt`, `GET /sitemap.xml` | không có UI |

## API

0 decorator FastAPI và 0 `route.ts` trong `apps/web`. Next.js phát sinh 2 route metadata từ các file bên dưới. Rewrite là điều hướng hạ tầng, không thêm handler nghiệp vụ công khai. [App](../../../../wattprint-nextjs/apps/web/app) · [Cấu hình](../../../../wattprint-nextjs/apps/web/next.config.ts)

| API metadata | Handler | Quyền | Màn hoặc nơi gọi |
|---|---|---|---|
| `GET /robots.txt` | [robots.ts](../../../../wattprint-nextjs/apps/web/app/robots.ts) | Công khai | không có UI, robot tìm kiếm |
| `GET /sitemap.xml` | [sitemap.ts](../../../../wattprint-nextjs/apps/web/app/sitemap.ts) | Công khai | không có UI, robot tìm kiếm |

## Màn hình

4 `page.tsx`. Layout, giao diện 404 và error boundary dùng chung nên không tính thêm trang.

| Mã | Route và file | Component chính | Hành động, trạng thái và thành phần con |
|---|---|---|---|
| 09-MH-01 | `/`, `/en`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/page.tsx) | `Hero`, `BillSplit`, `HowSteps`, `FeatureSection`, `ProofStats`, `WappiBand`, `ImpactLedger`, `FaqSection`, `CtaBand` | Điều hướng theo mục, đổi locale/chủ đề, chọn một trong 7 tab, mở FAQ, chạy thử Wappi và sang đăng nhập. Placeholder khi chờ một số khối. Câu trả lời và số liệu demo có sẵn. |
| 09-MH-02 | `/privacy`, `/en/privacy`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/privacy/page.tsx) | `PrivacyPolicyPage`, `SiteHeader`, `SiteFooter` | Đọc chính sách và thông tin liên hệ. Đổi ngôn ngữ, chủ đề, vào menu chung. Nội dung dịch tĩnh. |
| 09-MH-03 | `/terms`, `/en/terms`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/terms/page.tsx) | `TermsOfServicePage`, `SiteHeader`, `SiteFooter` | Đọc điều khoản, danh sách các hành vi bị cấm và thông tin liên hệ. Đổi ngôn ngữ, chủ đề, vào menu chung. Nội dung dịch tĩnh. |
| 09-MH-04 | `/[...rest]`, `/en/[...rest]`. [Page](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/%5B...rest%5D/page.tsx) · [404](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/not-found.tsx) | `CatchAll`, `NotFound` | Hiện thông báo đường dẫn không có, có liên kết về landing theo locale. |

Layout xác thực locale, cấp `NextIntlClientProvider` và `ThemeProvider`. Header và footer gắn ở từng trang landing/pháp lý. `error.tsx` là trạng thái lỗi riêng của nhóm locale, có **Thử lại** và **Về trang chủ**. [Layout](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/layout.tsx) · [Header](../../../../wattprint-nextjs/apps/web/components/site-header.tsx) · [Footer](../../../../wattprint-nextjs/apps/web/components/site-footer.tsx) · [Error](../../../../wattprint-nextjs/apps/web/app/%5Blocale%5D/error.tsx)

## Mobile

| Mã | WattPrint Expo |
|---|---|
| 09-MH-01, 09-NV-01, 09-NV-02 | Thiếu landing, tab sản phẩm và bản thử Wappi công khai. [Route Expo](../../../../wattprint-expo/src/app) |
| 09-NV-03, 09-NV-04 | Expo có luồng đăng nhập riêng. Route và menu công khai của web không có bản tương ứng. [Route xác thực](../../../../wattprint-expo/src/app/%28auth%29) |
| 09-MH-02, 09-MH-03, 09-NV-05 | Chưa thấy route điều khoản hoặc chính sách công khai trong Expo. [Route Expo](../../../../wattprint-expo/src/app) |
| 09-MH-04, 09-NV-06 | Expo đã có 404 và nút quay về `/` qua Expo Router. [Route 404](../../../../wattprint-expo/src/app/%2Bnot-found.tsx) · [Màn 404](../../../../wattprint-expo/src/screens/not-found/index.tsx) |
| 09-NV-07 | Metadata tìm kiếm thuộc Next.js. |

## Điểm lệch

| Quan sát | Nguồn |
|---|---|
| Tương tác Wappi công khai chạy theo timer và lấy ba bộ câu trả lời trong bản dịch. Nút thử chuyển khách sang trang đăng nhập. | [Wappi](../../../../wattprint-nextjs/apps/web/components/landing/wappi-band.tsx) · [Bản dịch](../../../../wattprint-nextjs/apps/web/messages/vi/landing.json) |
| Bảy tab sản phẩm hiển thị ảnh chụp theo chủ đề. Nội dung được cập nhật bằng ảnh và bản dịch, không phản ánh dữ liệu trực tiếp của hộ đang dùng. | [Tab sản phẩm](../../../../wattprint-nextjs/apps/web/components/landing/feature-section.tsx) · [Ảnh](../../../../wattprint-nextjs/apps/web/components/landing/product-shot.tsx) |

[Sơ đồ trạng thái bản thử Wappi](diagrams/thu-wappi.html)
