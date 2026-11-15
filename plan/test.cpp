#include <iostream>
#include <string>
#include <vector>
#include <cctype>
using namespace std;

enum class doiTuong { KHONGCO, HSSV, NGUOI_DI_LAM, SHIPPER };
enum class nhuCau { MUAXE, TRAGOP, DATCOC, THUEPIN, DOIPIN,
                    SO_SANH_XE_DIEN_XANG, XE_BAN_CHAY, KHAC };

struct nomalized {
    doiTuong doituong = doiTuong::KHONGCO;
    double nganSach = -1;      // -1 = không có
    double quangDuong = -1;    // -1 = không có
    vector<nhuCau> nhucau;     // rỗng = không có
};

void chatBot();
void menuChatBot();
void bocTachIntent(string inputUE);

bool coChua(const string& s, const string& k) {
    return s.find(k) != string::npos;
}

// lấy số đứng ngay trước từ khóa, ví dụ "8 trieu" -> 8, "8km" -> 8
double laySoTruoc(const string& s, const string& k) {
    size_t pos = s.find(k);
    if (pos == string::npos) return -1;
    int i = (int)pos - 1;
    while (i >= 0 && s[i] == ' ') i--;
    int end = i;
    while (i >= 0 && (isdigit(s[i]) || s[i] == '.' || s[i] == ',')) i--;
    if (end == i) return -1;
    string num = s.substr(i + 1, end - i);
    for (char& c : num) if (c == ',') c = '.';
    return stod(num);
}

struct SoDV {
    double v;        // giá trị số
    bool coDV;       // sau số có chữ đơn vị không
    string dv;       // đơn vị (đã chuẩn hóa)
    size_t endPos;   // vị trí kết thúc đơn vị
};

double docSo(string t, bool coDV) {
    int sep = 0;
    for (char c : t) if (c == '.' || c == ',') sep++;
    if (!coDV || sep > 1) {                 // 15.000.000 / 15,000,000 / 15000000
        string r;
        for (char c : t) if (c != '.' && c != ',') r += c;
        return stod(r);
    }
    for (char& c : t) if (c == ',') c = '.'; // 8,5 trieu -> 8.5
    return stod(t);
}

vector<SoDV> quetSo(const string& s) {
    vector<SoDV> kq;
    size_t n = s.size();
    for (size_t i = 0; i < n;) {
        if (!isdigit((unsigned char)s[i])) { i++; continue; }
        size_t j = i;
        while (j < n && (isdigit((unsigned char)s[j]) ||
              ((s[j] == '.' || s[j] == ',') && j + 1 < n && isdigit((unsigned char)s[j + 1]))))
            j++;
        string tok = s.substr(i, j - i);

        size_t k = j;
        while (k < n && s[k] == ' ') k++;
        size_t b = k;
        while (k < n && isalpha((unsigned char)s[k])) k++;
        string dv = s.substr(b, k - b);

        kq.push_back({docSo(tok, !dv.empty()), !dv.empty(), dv, k});
        i = j;
    }
    return kq;
}

// Trả về số TRIỆU, -1 nếu không có
double laySoTien(const string& s) {
    for (auto& x : quetSo(s)) {
        if (x.dv == "trieu" || x.dv == "tr" || x.dv == "m" || x.dv == "cu") {
            double v = x.v;
            size_t p = x.endPos;
            while (p < s.size() && s[p] == ' ') p++;
            if (s.compare(p, 4, "ruoi") == 0) v += 0.5;   // "8 triệu rưỡi"
            return v;
        }
        if (x.v >= 100000)                                  // 15000000, 15.000.000
            return x.v / 1000000.0;
    }
    return -1;
}

// Trả về số KM, -1 nếu không có
double laySoKm(const string& s) {
    for (auto& x : quetSo(s)) {
        if (x.dv == "km" || x.dv == "cay" || x.dv == "kilomet" ||
            x.dv == "kilometer" || x.dv == "kilometers")
            return x.v;
    }
    return -1;
}

int main() {
    string inputUE;
    bool flag = true;
    while(flag) {
        chatBot();
        menuChatBot();
        cout << "Nhap cau hoi cua ban hoac 0 de thoat: ";
        getline(cin, inputUE);

        if(inputUE == "0") flag = false;
        else bocTachIntent(inputUE);
    }
    return 0;
}

// bóc theo từ khóa trước. >> dùng cho thứ đơn giản, tiết kiệm chi phí, routing hợp lý
/*
Input → so khớp từ khóa → bắt được (mask ≠ 0): rule trả lời, không gọi model (workflow)
                        → không bắt được (mask = 0): Jev bóc ý định → LLM điều phối (gọi tool, tư vấn) (AI Agent)
                        */
// Khung kiến trúc thiết kế hiện tại là kiến trúc lai, lớp rule cho phần việc rõ ràng, lớp LLM cho phần không rõ ràng.
                    
void bocTachIntent(string inputUE) {
    string s = inputUE;
    for (char& c : s) c = tolower(c);   

    nomalized n;

    // ---- đối tượng ----
    if (coChua(s, "sinh vien") || coChua(s, "hoc sinh")) n.doituong = doiTuong::HSSV;
    else if (coChua(s, "shipper") || coChua(s, "giao hang") || coChua(s, "xe om"))              n.doituong = doiTuong::SHIPPER;
    else if (coChua(s, "di lam") || coChua(s, "cong so") || coChua(s, "dan van phong"))         n.doituong = doiTuong::NGUOI_DI_LAM;

    // nếu như bắt những từ khác như: giám đốc, dân kinh tế,.... >> dùng Jev để phân tích đối tượng
    // chỉ bắt cơ bản

    // ---- ngân sách (triệu) và quãng đường (km) ----
    n.nganSach   = laySoTien(s);
    n.quangDuong = laySoKm(s);

    // ---- nhu cầu ----
    if (coChua(s, "tra gop"))  n.nhucau.push_back(nhuCau::TRAGOP);
    if (coChua(s, "dat coc"))  n.nhucau.push_back(nhuCau::DATCOC);
    if (coChua(s, "thue pin")) n.nhucau.push_back(nhuCau::THUEPIN);
    if (coChua(s, "doi pin"))  n.nhucau.push_back(nhuCau::DOIPIN);
    if (coChua(s, "so sanh"))  n.nhucau.push_back(nhuCau::SO_SANH_XE_DIEN_XANG);
    if (coChua(s, "ban chay")) n.nhucau.push_back(nhuCau::XE_BAN_CHAY);
    if (coChua(s, "mua xe") || coChua(s, "de xuat") || coChua(s, "tu van"))
        n.nhucau.push_back(nhuCau::MUAXE);

    // ---- mask: bit0 đối tượng, bit1 ngân sách, bit2 quãng đường, bit3 nhu cầu ----
    int mask = 0;
    if (n.doituong != doiTuong::KHONGCO) mask |= 1;
    if (n.nganSach   >= 0)               mask |= 2;
    if (n.quangDuong >= 0)               mask |= 4;
    if (!n.nhucau.empty())               mask |= 8;

    cout << "Input cua UE: " << inputUE << endl;
    cout << "doi tuong=" << (int)n.doituong << ", ngan sach=" << n.nganSach
         << ", quang duong=" << n.quangDuong
         << ", so nhu cau=" << n.nhucau.size() << ", mask=" << mask << endl;

    // ---- xét từng case theo mask ----
    switch (mask) {
        case 0:   // tập rỗng
            cout << "[Case rong] chua co gi\n";
            cout << "De tu van sat nhu cau thuc te thi DaiDaiDi can mot so thong tin co ban cua ban nhu:" << endl;
            cout << "Ban nghe nghiep la gì? Ngan sach ban co the bo ra? Va Quang duong di hang ngay?" << endl;
            cout << "Ngoai ra ban co the tham khao mot so cau hoi mo cua DaiDaiDi dua theo menu duoi day" << endl;
            menuChatBot();
            break;
        case 1:   // chỉ có đối tượng (VD: "toi la sinh vien")
            cout << "[1 phan tu] chi co doi tuong\n";
            /* phản hồi mong muốn, **không dùng LLM, rule-based tiết kiệm và hiệu quả hơn và cũng đúng với yêu cầu: routing tiết kiệm, kiểm soát chi phí cho lưu lượng lớn.
            Chào bạn! Để mình tư vấn mẫu xe máy điện phù hợp, bạn cho mình biết thêm nhé:
                Mỗi ngày bạn đi học khoảng bao nhiêu km (cả đi và về)?
                Ngân sách bạn dự định khoảng bao nhiêu triệu?
            */

            // sau khi họ cung cấp theo thông tin này thì dựa theo catalog data_v4 mà trích thông tin phù hợp 
            break;

        case 2:   // chỉ có ngân sách (VD: toi co 8 trieu 1 thang)
            cout << "[1 phan tu] chi co ngan sach\n";
            cout << "De de xuat mau xe tiet kiem va phu hop voi ban nhat thi DaiDaiDi can biet them ve [quang duong] di chuyen hang ngay." << endl;
            // chỉ mới đề xuất mẫu xe nên chưa cần biết nghề nghiệp, sau khi họ cung cấp thông tin thì dựa vào catalog mà đễ xuất mẫu xe phù hợp.
            
            break;
        case 4:   // chỉ có quãng đường
            cout << "[1 phan tu] chi co quang duong\n";
            cout << "De de xuat mau xe tiet kiem va phu hop voi ban nhat thi DaiDaiDi can biet them ve [ngan sach] ban co the chi ra." << endl;
            // chỉ mới đề xuất mẫu xe nên chưa cần biết nghề nghiệp, sau khi họ cung cấp thông tin thì dựa vào catalog mà đễ xuất mẫu xe phù hợp.
            break;
        case 8:   // chỉ có nhu cầu
            cout << "[1 phan tu] chi co nhu cau\n";
            // đề xuất một số mẫu xe đang bán chạy cho khách và nói "hiện đây là những dòng xe được bán chạy bên vinfast"
            // đồng thời hỏi thăm thêm: Đề tối ưu chi phí và trải nghiệm cho bạn thì DaiDaiDi cần biết thêm về quãng đường, ngân sách, nghề nghiệp. 
            break;
        case 3:   // đối tượng + ngân sách
            cout << "[2 phan tu] doi tuong + ngan sach\n";
            // chỗ này cần UE cung cấp thêm quãng đường cần đi để đề xuất mẫu xe thích hợp.
            break;
        case 5:
            cout << "[2 phan tu] doi tuong + quang duong\n";
            // chỗ này cần UE cung cấp thêm ngân sách để đề xuất mẫu xe thích hợp.
            break;
        case 6:
            cout << "[2 phan tu] ngan sach + quang duong\n";
            // đề xuất một số mẫu xe dựa theo ngân sách và quãng đường 
            // đồng thời hỏi họ: để tối ưu trải nghiệm và tiết kiệm chi phí thì cần biết thêm nghề nghiệp
            break;
        case 7:
            cout << "[3 phan tu] doi tuong + ngan sach + quang duong\n";
            // với những thông tin trên đã đủ để đề xuất một số mẫu xe phù hợp với nhu cầu của họ. 
            break;
        case 9:
            cout << "[2 phan tu] doi tuong + nhu cau\n";
            // chỗ này cần UE cung cấp thêm ngân sách và quãng đường để đề xuất mẫu xe thích hợp.
            break;
        case 10:
            cout << "[2 phan tu] ngan sach + nhu cau\n";
            // chỗ này cần UE cung cấp thêm nghề nghiệp và quãng đường để đề xuất mẫu xe thích hợp.
            break;
        case 11:
            cout << "[3 phan tu] doi tuong + ngan sach + nhu cau\n";
            // cần UE cung cấp thêm quãng đường di chuyển để đề xuất mẫu xe thích hợp.
            break;
        case 12:
            cout << "[2 phan tu] quang duong + nhu cau\n";
            // cần biết thêm ngân sách để tư vấn
            break;
        case 13:
            cout << "[3 phan tu] doi tuong + quang duong + nhu cau\n";
            // cần biết thêm ngân sách để tư vấn 
            break;
        case 14:
            cout << "[3 phan tu] ngan sach + quang duong + nhu cau\n";
            // với những thông tin trên đã đủ để đề xuất một số mẫu xe phù hợp với nhu cầu của họ. 
            // đồng thời có thể hỏi thêm về nghê nghiệp để tiết kiệm chi phí, chọn mẫu đẹp.
            break;

        case 15:  
            cout << "[4 phan tu] du thong tin\n";
            // đề xuất mẫu xe được cung cấp trong catalog.
            break;
        default:
            cout << "[mask " << mask << "] chua xu ly\n";
    }

    // Chỉ khi khách nói theo kiểu code không hiểu nổi (ví dụ “ba mẹ cho tui 8 triệu một tháng, mà nhà xa lắm”) thì mới gọi LLM để bóc tách ý định.
    // Ví dụ UE: Ba mẹ cho tui 8 triệu một tháng, mà nhà xa lắm. 
    // >> bắt đầu lấy inputUE > bỏ vào Jev để Jev bóc tách ý định > sau đó dùng LLM điều phối
    /*
    Ví dụ mô phỏng 
    Mô phỏng sau dùng số xác suất và dữ liệu xe minh họa, không phải kết quả chạy thật.

        Bước 1: So khớp từ khóa → mask = 0
        Code hiện tại chỉ so khớp chữ không dấu, nên “triệu” không bị nhận là tiền. Câu cũng không có từ khóa đối tượng, quãng đường (km) hay nhu cầu nào, nên rule không bắt được gì và chuyển sang đường LLM. (Nếu code đã bỏ dấu thì “8 trieu” sẽ được bắt, mask = 2, rule xử lý luôn.)

        Bước 2: Jev bóc tách ý định
        Jev chọn trong danh sách ý định có sẵn và trả về xác suất:

        recommend_vehicle  0.78
        unclear            0.12
        vehicle_info       0.04
        ...

        Ý định cao nhất là recommend_vehicle và xác suất vượt ngưỡng (ví dụ 0.6), nên đi tiếp, không phải hỏi lại. Các thông tin số do regex trích: ngân sách = 8 triệu, quãng đường = chưa có (khách chỉ nói “xa lắm”, không có số km).

        Bước 3: LLM điều phối
        LLM nhận tin nhắn gốc, ý định và các thông tin đã trích. Nó thấy có ngân sách nên tự quyết định gọi search_vehicles(budget_million=8) trước khi hỏi gì.

        Tool trả về rỗng: giả sử catalog như bản mẫu bạn đưa, mẫu rẻ nhất là Amio 11,6 triệu, cao hơn 8 triệu. Ngay cả khi nới 20% (9,6 triệu) cũng không có xe.
        LLM đọc kết quả rồi quyết định bước tiếp là trả lời và hỏi lại, không gọi thêm tool.

        Bước 4: Kiểm tra số liệu
        Số 11,6 triệu và tên Amio phải có trong kết quả tool và có nhãn nguồn. Nếu có số nào không khớp thì sinh lại hoặc dùng câu mẫu.

        Bước 5: Phản hồi

        Mình ghi nhận bạn có khoảng 8 triệu. Hiện mẫu rẻ nhất trong danh mục là Amio, giá 11,6 triệu [vehicles.json · vinfast-amio], nên 8 triệu chưa đủ mua trọn gói một lần. Để mình tư vấn sát hơn, bạn cho mình biết:

        8 triệu này là tiền bạn có sẵn để mua, hay là số tiền bạn có thể dành mỗi tháng?
        “Nhà xa” là khoảng bao nhiêu km mỗi ngày (cả đi và về)?

        Nguồn: catalog data_v4. Thông số mang tính ước tính, vui lòng xác nhận tại showroom.

        Điểm quan trọng: LLM tự gọi tool để kiểm tra trước khi trả lời, và chưa đoán ngân sách là giá mua hay tiền theo tháng. Khi khách trả lời hai câu hỏi trên, thông tin được lưu vào bộ nhớ hội thoại và lượt sau có thể quay lại đường rule (mask đủ) hoặc đi tiếp bằng LLM tùy câu trả lời.

    */
    cout << endl;
}

void chatBot() {
    cout << "Xin chao, toi la DaiDaiDi. Rat vui duoc phuc vu ban." << endl;
    cout << "Ban can tu van gi nhi." << endl;
}

void menuChatBot() {
    string choice;
    cout << "===========Mot so thong tin co the goi y===========" << endl;
    cout << "1. Tu van mot so mau xe ban chay?" << endl;
    cout << "2. Hinh thuc thanh toan, dat coc, tra gop" << endl;
    cout << "3. Co the thue pin, doi pin duoc khong?" << endl;
    cout << "4. So sanh xe dien va xe xang?" << endl;
    cout << "5. Showroom vinfast gan cho toi nhat?" << endl;
    cout << "==================================================" << endl;
    cout << "Lua chon cua UE: "; 
    getline(cin, choice);

    switch(choice) {
        case "1":
            // xuất trong catalog một số mẫu xe có lượt bán cao nhất.(thuật toán được lựa chọn chưa bàn tới)
            break;
        case "2":
            // Hình thức thanh toán:
            // Trả tiền một lần: Trả tiền mặt hoặc chuyển khoản tại showroom, không thực hiện online
            // Đặt cọc và trả góp tùy theo mẫu xe: yêu cầu người dùng đưa ra mẫu xe cần đặt cọc và trả góp (ở đây chỉ thực hiện chức năng tư vấn dựa trên thông tin trong catalog, nói các quy trình liên quan nếu UE muốn làm)
            // Cung cấp thêm thông tin như: Có chế độ "Trả góp" thêm thanh navigation, bảo UE vào đó và nhập mẫu xe tương ứng để thấy trực quan hơn.
            // Nếu UE muốn thực hiện đặt cọc và trả góp qua web thì phải được chuyển cho HITL chứ AI tuyệt đối không thực hiện. AI chỉ thực hiện chức năng TƯ VẤN VÀ TRÍCH NGUỒN CÓ CĂN CỨ DỰA VÀO C
            break;
        case "3":
            // cần người dùng cung cấp mẫu xe để đề xuất giá thuê pin/ đổi pin.
            break;
        case "4":
            // cần người dùng cung cấp mẫu xe để so sánh với xe xăng
            break;
        case "5":
            //hiện chưa biết dùng thuật toán gì để định vị người dùng và showroom gần nhất (có thể để người dùng tự nhập tay địa chỉ hoặc truy cập thông qua GPS)
            break;
        default:
            cout << "Lua chon khong hop le" << endl;
    }


}