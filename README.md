# 🖼️Scalable-Image-Management-Service

In modern organizations, images are not just files — they are **business assets**.  
From **profile photos**, **documents**, **product images**, to **media processing pipelines**, companies need a **secure, scalable backend** to store, manage, and control image access.

This project simulates an **organization-level image management system**, built using **FastAPI**, focusing on **security, versioning, and controlled access** for image data.

---

## 🏢 Organization-Level Use Case

In a real-world enterprise application:

- Multiple users upload images (documents, photos, assets)
- Images may be **private** or **public**
- Images should **never be overwritten**
- Each modification (resize, compress) must be **traceable**
- Only authorized users should access sensitive images
- Admins should have full visibility

This system solves those problems by:
- Separating **image metadata** from **image versions**
- Applying **role-based access control**
- Maintaining a **complete image history**

---

## 🚀 Why This Project?

After working extensively with **tabular data**, this project explores how to design backend systems for **non-tabular (binary/image) data**, covering:

- Image storage and metadata handling
- Image versioning without overwriting originals
- Secure access using JWT authentication
- Role-based authorization (Admin / User)
- Scalable API design using FastAPI

This project is designed to be **interview-ready**, not just CRUD-based.

---

## 🌟 Key Features

- ✅ JWT Authentication (Bearer Token)
- 🔐 Role-Based Access Control (ADMIN / USER)
- 🖼️ Image Upload & Storage
- 🧩 Image Version History (Original, Resized, Processed)
- 🔒 Public / Private Image Access
- 📁 Disk-based image storage with DB references
- 🧠 Strong authorization checks at API level
---

## 🧱 Core Design Principle

> **Image privacy belongs to the IMAGE, not the VERSION**

- `Images` table controls **ownership and privacy**
- `ImageVersions` table stores **processing history**
- Every version access is validated through the parent image

This avoids security loopholes and supports scalable versioning.

---

## 🗄 Database Tables

### 👤 Users
- User identity
- Role (ADMIN / USER)

### 🖼 Images
- Image metadata
- Owner ID
- Privacy flag (public / private)
- Current active version
- Created timestamp

### 🧩 Image Versions
- Image processing history
- File path on disk
- Processing type (ORIGINAL, RESIZED)
- Format (jpg / png)
- Created timestamp

---

## 🔄 Project Workflow

### 1️⃣ Authentication
- User logs in using credentials
- JWT token is generated
- Token is sent via:
Authorization: Bearer <token>

### 2️⃣ Image Upload
- User uploads an image via API
- Image is stored in `/uploads`
- Metadata saved in `Images`
- Original version saved in `ImageVersions`

### 3️⃣ Access Control
- Admin → Access all images
- Owner → Access own images
- Others → Access only public images

### 4️⃣ Image Versioning
- Any resize or processing creates a new version
- Original image is never overwritten
- Complete version history is preserved

---

## 📡 API Endpoints Overview

### 🔐 Authentication
- `POST /signup` → Register user
- `POST /login` → Login & get JWT token

### 🖼 Images
- `POST /images` → Upload image
- `GET /images` → List accessible images
- `PATCH /images/{image_id}/privacy` → Change public/private

### 🧩 Image Versions
- `GET /images/{image_id}/versions`
- `GET /images/{image_id}/versions/{version_id}/file`

> All image version access is validated via `image_id`.

---

## 🛠 Tech Stack

| Layer | Technology |
|-----|------------|
| Backend | FastAPI, Uvicorn |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT (python-jose) |
| Password Hashing | Passlib (PBKDF2) |
| Image Processing | Pillow |
| Validation | Pydantic |

---

## 📂 Project Structure

app/
├── uploads/ # Stored image files
├── main.py # API routes
├── db_models.py # SQLAlchemy models
├── jwt_auth.py # Authentication & JWT logic
├── connection.py # Database connection

---
## 🎯 What This Project Demonstrates

- Backend design for non-tabular data
- Secure file access patterns
- Image versioning strategy
- Role-based authorization
- Production-grade API design


