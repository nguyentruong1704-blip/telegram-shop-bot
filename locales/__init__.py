from .vi import VI

def get_text(key, lang="vi", **kwargs):
    """
    Hàm lấy ngôn ngữ dựa trên key và trả về văn bản tương ứng.
    """
    # Mặc định sử dụng bộ ngôn ngữ VI bạn đã soạn
    # Nếu sau này có thêm EN, bạn có thể bổ sung logic chọn tại đây
    texts = VI
    
    # Lấy giá trị từ dict, nếu không tìm thấy key thì trả về chính key đó 
    # (để tránh lỗi crash bot nếu thiếu từ khóa)
    res = texts.get(key, key)
    
    # Nếu có các tham số truyền vào như {name}, {price}, {balance}
    # thì thực hiện format chuỗi
    if kwargs and isinstance(res, str):
        try:
            return res.format(**kwargs)
        except (KeyError, ValueError, IndexError):
            # Nếu lỗi format (ví dụ thiếu biến truyền vào), trả về chuỗi gốc
            return res
            
    return res