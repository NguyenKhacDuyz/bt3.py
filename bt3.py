# ==========================================
# Bài thực hành 3: Co-working Space API
# Sinh viên: Bùi Minh Hiếu - n25dtcn020
# ==========================================

from fastapi import FastAPI, HTTPException, Query, status, Response
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import date

app = FastAPI(title="Co-working Space API")

# --- 1. ĐỊNH NGHĨA MODEL ---

class DeskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"

class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"

class DeskBase(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(..., gt=0, description="Giá thuê phải lớn hơn 0")
    status: DeskStatus

class DeskCreate(DeskBase):
    pass

class DeskUpdate(DeskBase):
    pass

class DeskResponse(DeskBase):
    id: int

class BookingBase(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: date
    payment_status: PaymentStatus

class BookingCreate(BookingBase):
    pass

class BookingResponse(BookingBase):
    id: int

# --- DATABASE TẠM THỜI (IN-MEMORY) ---
desks_db: List[dict] = [
    {"id": 1, "desk_number": "DESK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DESK-B-05", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "UNAVAILABLE"},
]

bookings_db: List[dict] = [
    {"id": 1, "desk_id": 1, "customer_name": "Nguyen Van A", "booking_date": date(2024, 7, 10), "payment_status": "PAID"}
]

desk_id_counter = 3

# --- 2. API ENDPOINTS CHO DESKS ---

@app.post("/desks", response_model=DeskResponse, status_code=status.HTTP_201_CREATED)
def create_desk(desk: DeskCreate):
    global desk_id_counter
    if any(d["desk_number"] == desk.desk_number for d in desks_db):
        raise HTTPException(status_code=400, detail="Desk number already exists")
    
    new_desk = desk.model_dump()
    new_desk["id"] = desk_id_counter
    desks_db.append(new_desk)
    desk_id_counter += 1
    return new_desk

@app.get("/desks", response_model=List[DeskResponse])
def get_desks(
    zone_keyword: Optional[str] = Query(None, description="Tìm theo chuỗi trong zone"),
    max_price: Optional[float] = Query(None, description="Giá tối đa"),
    status: Optional[DeskStatus] = Query(None, description="Lọc theo trạng thái")
):
    result = desks_db
    
    if zone_keyword:
        kw = zone_keyword.lower()
        result = [d for d in result if kw in d["zone"].lower()]
        
    if max_price is not None:
        result = [d for d in result if d["price_per_day"] <= max_price]
        
    if status:
        result = [d for d in result if d["status"] == status.value]
        
    return result

@app.get("/desks/{desk_id}", response_model=DeskResponse)
def get_desk_detail(desk_id: int):
    for d in desks_db:
        if d["id"] == desk_id:
            return d
    raise HTTPException(status_code=404, detail="Desk not found")

@app.put("/desks/{desk_id}", response_model=DeskResponse)
def update_desk(desk_id: int, desk_update: DeskUpdate):
    for idx, d in enumerate(desks_db):
        if d["id"] == desk_id:
            if d["desk_number"] != desk_update.desk_number:
                if any(ext_d["desk_number"] == desk_update.desk_number for ext_d in desks_db):
                    raise HTTPException(status_code=400, detail="Desk number already exists")
            
            updated_data = desk_update.model_dump()
            updated_data["id"] = desk_id
            desks_db[idx] = updated_data
            return updated_data
    raise HTTPException(status_code=404, detail="Desk not found")

@app.delete("/desks/{desk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):
    for idx, d in enumerate(desks_db):
        if d["id"] == desk_id:
            desks_db.pop(idx)
            return Response(status_code=status.HTTP_204_NO_CONTENT)
    raise HTTPException(status_code=404, detail="Desk not found")

# --- 3. API ENDPOINTS CHO BOOKINGS ---

@app.post("/bookings", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(booking: BookingCreate):
    # 1. Kiểm tra bàn tồn tại
    target_desk = next((d for d in desks_db if d["id"] == booking.desk_id), None)
    if not target_desk:
        raise HTTPException(status_code=404, detail="Desk not found in system")
    
    # 2. Kiểm tra trạng thái AVAILABLE
    if target_desk["status"] != DeskStatus.AVAILABLE:
        raise HTTPException(status_code=400, detail="Desk is not available for booking")
    
    # 3. Kiểm tra Overbooking (Dùng List Comprehension theo yêu cầu)
    conflicting_bookings = [
        b for b in bookings_db 
        if b["desk_id"] == booking.desk_id and b["booking_date"] == booking.booking_date
    ]
    if conflicting_bookings:
        raise HTTPException(status_code=400, detail="Desk is already booked for this date")
    
    # 4. Tạo ID tự động: max(id) + 1
    new_id = max([b["id"] for b in bookings_db], default=0) + 1
    
    # 5. Lưu vào DB
    new_booking = booking.model_dump()
    new_booking["id"] = new_id
    bookings_db.append(new_booking)
    
    return new_booking

@app.get("/bookings", response_model=List[BookingResponse])
def get_bookings():
    return bookings_db
