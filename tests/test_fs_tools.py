from pathlib import Path

from fs_tools import list_files, read_file, search_in_file, write_file


def test_read_txt():
    result = read_file("resumes/resume_01_aarav.txt")
    assert result["success"] is True
    assert "Python" in result["content"]


def test_read_docx():
    result = read_file("resumes/resume_05_kabir.docx")
    assert result["success"] is True
    assert "Java" in result["content"]


def test_read_pdf():
    result = read_file("resumes/resume_07_rahul.pdf")
    assert result["success"] is True
    assert "Spring Boot" in result["content"]


def test_list_files_with_extension():
    result = list_files("resumes", ".txt")
    assert result
    assert all(item["extension"] == ".txt" for item in result)


def test_list_files_without_extension():
    result = list_files("resumes")
    assert len(result) >= 7


def test_write_file(tmp_path: Path):
    target = tmp_path / "nested" / "output.txt"
    result = write_file(str(target), "hello")
    assert result["success"] is True
    assert target.read_text(encoding="utf-8") == "hello"


def test_search_is_case_insensitive():
    result = search_in_file("resumes/resume_01_aarav.txt", "PYTHON")
    assert result["success"] is True
    assert result["match_count"] >= 1
    assert "Python" in result["matches"][0]["line"]


def test_missing_file():
    result = read_file("resumes/does-not-exist.txt")
    assert result["success"] is False
