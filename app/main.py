from sqlalchemy.orm import Session
from datetime import timedelta
from typing import List
from app.connection import get_db, engine
from app.db_models import Users, Base
from app.jwt_auth import (
    verify_password,
    create_access_token,
    get_current_user,
    get_password_hash
)
from pydantic import BaseModel
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from uuid import uuid4
import os, shutil
from PIL import Image
from app.connection import get_db, engine
from app.db_models import Users, Images, ImageVersions, Base
from app.jwt_auth import get_current_user
from fastapi.responses import FileResponse


#App initialization
app = FastAPI(title="Image Upload & Processing System")

Base.metadata.create_all(bind=engine)

#Pydantic models
class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: str  # ADMIN / USER


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str

    class Config:
        orm_mode = True


class LoginCredentials(BaseModel):
    username: str
    password: str


class ImageUploadRequest(BaseModel):
    original_filename: str
    is_private: bool = True


class ImageUploadResponse(BaseModel):
    id: int
    owner_id: int
    original_filename: str
    is_private: bool
    current_version_id: int | None
    created_at: datetime

    class Config:
        orm_mode = True



class ImageVersionCreate(BaseModel):
    processing_type: str
    format: str


class ImageVersionResponse(BaseModel):
    id: int
    image_id: int
    file_path: str
    processing_type: str
    format: str
    created_at: datetime

    class Config:
        orm_mode = True



#Authentication endpoints
#Register new user

@app.post("/signup", status_code=status.HTTP_201_CREATED, tags=["Authentication"])
def create_user(user: UserCreate, db: Session = Depends(get_db)):

    if db.query(Users).filter(Users.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")

    if db.query(Users).filter(Users.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")

    hashed_password = get_password_hash(user.password)

    db_user = Users(
        username=user.username,
        email=user.email,
        password=hashed_password,
        role=user.role
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return {"message": "User created successfully"}

#Login user and return JWT token

@app.post("/login", tags=["Authentication"])
def login(
    credentials: LoginCredentials,
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.username == credentials.username
    ).first()

    if not user or not verify_password(credentials.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=30)
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


#Admin-only endpoint to list all users

@app.get("/users", response_model=List[UserResponse], tags=["Users"])
def get_all_users(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    if current_user.role == "ADMIN":
        return db.query(Users).all()
    
    return db.query(Users).filter(Users.id == current_user.id).all()

#Get user by ID (Admin only)
@app.get("/users/{user_id}", response_model=UserResponse, tags=["Users"])
def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin access required")

    user = db.query(Users).filter(Users.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user

#Delete user by ID (Admin only)
@app.delete("/users/{user_id}", tags=["Users"])
def delete_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin access required")

    user = db.query(Users).filter(Users.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user)
    db.commit()

    return {"message": "User deleted successfully"}

#Upload image endpoint
UPLOAD_DIR = "app/uploads/images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/images", status_code=status.HTTP_201_CREATED, tags=["Images"])
def upload_image(
    file: UploadFile = File(...),
    is_private: bool = False,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    # Validate file type
    extension = file.filename.split(".")[-1].lower()
    if extension not in {"jpg", "jpeg", "png"}:
        raise HTTPException(status_code=400, detail="Invalid image type")

    # Save file to disk
    unique_name = f"{uuid4()}.{extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Create Images row
    image = Images(
        owner_id=current_user.id,
        original_filename=file.filename,
        is_private=is_private
    )
    db.add(image)
    db.commit()
    db.refresh(image)

    # Create ImageVersions row (ORIGINAL)
    version = ImageVersions(
        image_id=image.id,
        file_path=file_path,
        processing_type="ORIGINAL",
        format=extension
    )
    db.add(version)
    db.commit()
    db.refresh(version)

    # Link current version
    image.current_version_id = version.id
    db.commit()

    return {"message": "Image uploaded successfully", "image_id": image.id}

#List images endpoint (Admin sees all, users see their own)
@app.get("/images", tags=["Images"])
def list_images(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    if current_user.role == "ADMIN":
        return db.query(Images).all()

    return db.query(Images).filter(
        Images.owner_id == current_user.id
    ).all()

#Update image privacy endpoint (only owner can update)
@app.patch("/images/{image_id}/privacy", tags=["Images"])
def update_image_privacy(
    image_id: int,
    is_private: bool,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    image = db.query(Images).filter(Images.id == image_id).first()

    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    if image.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    image.is_private = is_private
    db.commit()

    return {"message": "Privacy updated"}

#Delete image endpoint (only owner can delete)
@app.delete("/images/{image_id}", tags=["Images"])
def delete_image(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    image = db.query(Images).filter(Images.id == image_id).first()

    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    if image.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    versions = db.query(ImageVersions).filter(
        ImageVersions.image_id == image.id
    ).all()

    for v in versions:
        if os.path.exists(v.file_path):
            os.remove(v.file_path)

    db.query(ImageVersions).filter(
        ImageVersions.image_id == image.id
    ).delete()

    db.delete(image)
    db.commit()

    return {"message": "Image deleted successfully"}


#List image versions endpoint (Admin can see all, users can see their own or public images)
@app.get("/images/{image_id}/versions", tags=["Image Versions"])
def list_image_versions(
    image_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    # Check image exists
    image = db.query(Images).filter(Images.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    # Privacy check
    if image.is_private==True and image.owner_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Access denied")

    # Fetch versions
    versions = db.query(ImageVersions).filter(
        ImageVersions.image_id == image_id
    ).order_by(ImageVersions.created_at).all()

    return versions

#Get specific image version endpoint (Admin can see all, users can see their own or public images)
@app.get(
    "/images/{image_id}/versions/{version_id}/file",
    tags=["Image Versions"]
)
def get_image_version_file(
    image_id: int,
    version_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    # Step 1: Get image
    image = db.query(Images).filter(Images.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    # Step 2: Privacy check (SINGLE SOURCE OF TRUTH)
    if (
        image.is_private
        and image.owner_id != current_user.id
        and current_user.role != "ADMIN"
    ):
        raise HTTPException(status_code=403, detail="Access denied")

    # Step 3: Get version (must belong to image)
    version = db.query(ImageVersions).filter(
        ImageVersions.id == version_id,
        ImageVersions.image_id == image_id
    ).first()

    if not version:
        raise HTTPException(
            status_code=404,
            detail="Version does not belong to this image"
        )

    # Step 4: Return file
    return FileResponse(version.file_path)


#Image processing endpoint - Resize (only owner can process)
@app.post("/images/{image_id}/resize", tags=["Image Versions"])
def resize_image(
    image_id: int,
    width: int,
    height: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    # Fetch image
    image = db.query(Images).filter(Images.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    # Authorization
    if image.owner_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Not allowed")

    # Get current version
    current_version = db.query(ImageVersions).filter(
        ImageVersions.id == image.current_version_id
    ).first()

    # Load image from disk
    img = Image.open(current_version.file_path)
    resized_img = img.resize((width, height))

    # Save resized image
    extension = current_version.format
    new_filename = f"{uuid4()}.{extension}"
    new_path = os.path.join("app/uploads/images", new_filename)

    resized_img.save(new_path)

    # Create new version
    new_version = ImageVersions(
        image_id=image.id,
        file_path=new_path,
        processing_type="RESIZED",
        format=extension
    )
    db.add(new_version)
    db.commit()
    db.refresh(new_version)

    # Update current version
    image.current_version_id = new_version.id
    db.commit()

    return {
        "message": "Image resized successfully",
        "new_version_id": new_version.id
    }






