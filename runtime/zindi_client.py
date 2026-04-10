from __future__ import annotations

import os
import re
import zipfile
import tarfile
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


def load_local_env(start_path: Optional[str] = None) -> None:
    base = Path(start_path or __file__).resolve().parent
    candidates = [base / ".env", base.parent / ".env"]
    for env_path in candidates:
        if not env_path.exists():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


class ZindiError(Exception):
    pass


class ZindiClient:
    def __init__(self, username: str, password: str, base_url: str = "https://zindi.africa", api_base_url: str = "https://api.zindi.africa/v1"):
        if not username or not password:
            raise ZindiError("ZINDI_USERNAME and ZINDI_PASSWORD must be set")

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) OpenClaw-ZindiRuntime/0.1",
                "Referer": base_url,
                "Current-Url": f"{base_url.rstrip('/')}/signin",
            }
        )
        self.base_url = base_url.rstrip("/")
        self.api_base_url = api_base_url.rstrip("/")
        self.username = username
        self.password = password
        self.auth_token: Optional[str] = None

    @classmethod
    def from_env(cls) -> "ZindiClient":
        load_local_env()
        return cls(
            username=os.getenv("ZINDI_USERNAME", ""),
            password=os.getenv("ZINDI_PASSWORD", ""),
        )

    def login(self) -> None:
        login_url = f"{self.api_base_url}/auth/signin"
        payload = {
            "username": self.username,
            "password": self.password,
        }
        response = self.session.post(login_url, json=payload, timeout=30)
        response.raise_for_status()

        try:
            data = response.json()
        except Exception as exc:
            raise ZindiError(f"Login did not return JSON: {exc}") from exc

        auth_token = (data.get("data") or {}).get("auth_token")
        if not auth_token:
            raise ZindiError("Login response did not include data.auth_token")

        self.auth_token = auth_token
        self.session.headers.update({"Auth-Token": auth_token})

    def list_open_competitions(self, limit: int = 10) -> List[Dict[str, str]]:
        html = self._get(f"/competitions")
        soup = BeautifulSoup(html, "html.parser")
        competitions: List[Dict[str, str]] = []
        seen = set()

        for link in soup.select('a[href*="/competitions/"]'):
            href = link.get("href")
            title = " ".join(link.get_text(" ", strip=True).split())
            if not href or not title:
                continue
            if "/competitions/" not in href:
                continue
            slug = href.rstrip("/").split("/")[-1]
            if not slug or slug in seen:
                continue
            seen.add(slug)
            competitions.append(
                {
                    "slug": slug,
                    "title": title,
                    "url": urljoin(self.base_url, href),
                }
            )
            if len(competitions) >= limit:
                break

        return competitions

    def get_competition_page(self, competition_slug: str) -> str:
        return self._get(f"/competitions/{competition_slug}")

    def get_competition_details(self, competition_slug: str) -> Dict:
        response = self.session.get(f"{self.api_base_url}/competitions/{competition_slug}", timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("data") or {}

    def get_my_participation(self, competition_slug: str) -> Optional[Dict]:
        response = self.session.get(
            f"{self.api_base_url}/competitions/{competition_slug}/participations/my_participation",
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("data")

    def join_competition(self, competition_slug: str) -> str:
        details = self.get_competition_details(competition_slug)
        if details.get("is_participant"):
            return f"Already enrolled in {competition_slug}"

        payload = {"id": competition_slug, "secret_code": None}
        response = self.session.post(
            f"{self.api_base_url}/competitions/{competition_slug}/participations",
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        return f"Enrollment attempted for {competition_slug}"

    def download_competition_files(self, competition_slug: str, out_dir: str) -> List[str]:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        details = self.get_competition_details(competition_slug)
        datafiles = details.get("datafiles") or []
        if not datafiles:
            return []

        downloaded: List[str] = []
        for item in datafiles:
            filename = item.get("filename")
            if not filename:
                continue
            download_url = f"{self.api_base_url}/competitions/{competition_slug}/files/{filename}"
            destination = out_path / filename
            response = self.session.get(download_url, timeout=300)
            response.raise_for_status()
            with open(destination, "wb") as file_obj:
                file_obj.write(response.content)
            downloaded.append(str(destination))
            downloaded.extend(self._extract_archive_if_needed(destination))

        return downloaded

    def submit_prediction(self, competition_slug: str, file_path: str, message: str) -> str:
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            raise ZindiError(f"Submission file not found: {file_path}")

        with open(file_path_obj, "rb") as upload_file:
            files = {"file": (file_path_obj.name, upload_file, "text/csv")}
            data = {"comment": message}
            response = self.session.post(
                f"{self.api_base_url}/competitions/{competition_slug}/submissions",
                data=data,
                files=files,
                timeout=300,
            )

        response.raise_for_status()
        try:
            payload = response.json()
        except Exception as exc:
            raise ZindiError(f"Submission did not return JSON: {exc}") from exc

        submission = (payload.get("data") or {})
        submission_id = submission.get("id")
        if submission_id is None:
            return f"Submission attempted for {competition_slug} with file {file_path_obj.name}"
        return f"Submission created for {competition_slug} with id {submission_id}"

    def _get(self, path: str) -> str:
        response = self.session.get(urljoin(self.base_url, path), timeout=30)
        response.raise_for_status()
        return response.text

    @staticmethod
    def _looks_like_login_page(html: str) -> bool:
        return "sign in" in html.lower() and "user[password]" in html

    @staticmethod
    def _page_indicates_joined(soup: BeautifulSoup) -> bool:
        page_text = soup.get_text(" ", strip=True).lower()
        return any(
            phrase in page_text
            for phrase in [
                "you are participating",
                "joined competition",
                "leave competition",
                "my submissions",
            ]
        )

    @staticmethod
    def _find_submission_form(soup: BeautifulSoup):
        for form in soup.select("form"):
            action = (form.get("action") or "").lower()
            text = form.get_text(" ", strip=True).lower()
            if "submission" in action or "submit" in text:
                return form
        return None

    @staticmethod
    def _extract_download_links(soup: BeautifulSoup) -> List[str]:
        links: List[str] = []
        for link in soup.select("a[href]"):
            href = link.get("href", "")
            text = " ".join(link.get_text(" ", strip=True).lower().split())
            href_lower = href.lower()
            if any(token in href_lower for token in ["download", "/files/", "/data/", ".zip", ".csv", ".tar", ".gz"]):
                links.append(href)
                continue
            if any(token in text for token in ["download", "train", "test", "sample submission", ".csv", ".zip"]):
                links.append(href)
        return links

    @staticmethod
    def _extract_archive_if_needed(path: Path) -> List[str]:
        extracted: List[str] = []
        suffixes = [s.lower() for s in path.suffixes]

        try:
            if path.suffix.lower() == ".zip":
                with zipfile.ZipFile(path, "r") as zf:
                    zf.extractall(path.parent)
                    extracted.extend(str(path.parent / name) for name in zf.namelist())
            elif suffixes[-2:] == [".tar", ".gz"] or path.suffix.lower() in {".tar", ".gz", ".tgz"}:
                with tarfile.open(path, "r:*") as tf:
                    tf.extractall(path.parent)
                    extracted.extend(str(path.parent / name) for name in tf.getnames())
        except Exception:
            return []

        return extracted

    @staticmethod
    def _extract_form_inputs(form) -> Dict[str, str]:
        payload: Dict[str, str] = {}
        for input_tag in form.select("input[name]"):
            input_type = (input_tag.get("type") or "text").lower()
            if input_type == "file":
                continue
            payload[input_tag["name"]] = input_tag.get("value", "")
        for textarea in form.select("textarea[name]"):
            payload[textarea["name"]] = textarea.get_text("", strip=True)
        return payload

    @staticmethod
    def _filename_from_url(url: str) -> str:
        cleaned = url.split("?")[0].rstrip("/")
        name = cleaned.split("/")[-1] or "downloaded_file"
        if "." not in name:
            name = f"{name}.bin"
        return re.sub(r"[^A-Za-z0-9._-]", "_", name)
