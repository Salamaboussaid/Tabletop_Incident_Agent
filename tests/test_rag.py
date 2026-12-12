"""Tests du module RAG sans Gemini : embeddings factices et base ChromaDB en mémoire."""
import importlib.util
import uuid
import zipfile
from pathlib import Path

import chromadb
import pytest

import src.rag as rag


def faux_embed(texts, retries=6):
    # vecteur déterministe : le contenu change le vecteur, la requête « ransomware » est proche des textes qui en parlent
    return [[1.0 if "ransomware" in t.lower() else 0.0, 1.0 if "tabletop" in t.lower() else 0.0, 0.1] for t in texts]


def fabriquer_docx(chemin, paragraphes):
    corps = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphes)
    xml = f'<?xml version="1.0"?><w:document xmlns:w="x"><w:body>{corps}</w:body></w:document>'
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("word/document.xml", xml)


@pytest.fixture
def base(monkeypatch):
    col = chromadb.EphemeralClient().get_or_create_collection("t_" + uuid.uuid4().hex)
    monkeypatch.setattr(rag, "_get_collection", lambda: col)
    monkeypatch.setattr(rag, "embed", faux_embed)
    return col


def test_chunk_text_taille_et_chevauchement():
    texte = "".join(f"{i % 10}" for i in range(3000))
    morceaux = rag.chunk_text(texte, size=1200, overlap=200)
    assert all(len(m) <= 1200 for m in morceaux)
    assert morceaux[0][-200:] == morceaux[1][:200]          # le chevauchement évite de couper une idée


def test_chunk_text_ecarte_les_fragments_trop_courts():
    assert rag.chunk_text("court") == []
    assert len(rag.chunk_text("x" * 150)) == 1


def test_pages_docx_lit_le_texte_et_decoupe_en_blocs(tmp_path):
    f = tmp_path / "manuel.docx"
    fabriquer_docx(f, ["Premier paragraphe &amp; suite.", "A" * 2990, "B" * 2990])
    pages = rag.pages_docx(str(f), taille_page=3000)
    assert len(pages) == 3 and "Premier paragraphe & suite." in pages[0]


def test_ingest_docx_puis_recherche_cite_la_source(base, tmp_path):
    fabriquer_docx(tmp_path / "cisa_test.docx", ["Ransomware response plan. " * 20, "Tabletop exercise injects. " * 20])
    rag.ingest(str(tmp_path), batch=5, pause=0)
    assert base.count() > 0
    res = rag.search("ransomware containment", k=2)
    assert res[0]["source"] == "cisa_test.docx" and isinstance(res[0]["page"], int)
    assert "ransomware" in res[0]["text"].lower()


def test_ingest_relancable_sans_doublons(base, tmp_path):
    fabriquer_docx(tmp_path / "doc.docx", ["Ransomware playbook. " * 30])
    rag.ingest(str(tmp_path), batch=5, pause=0)
    n = base.count()
    rag.ingest(str(tmp_path), batch=5, pause=0)
    assert base.count() == n


def test_ingest_dossier_vide(base, tmp_path, capsys):
    rag.ingest(str(tmp_path), pause=0)
    assert "Aucun PDF ou DOCX" in capsys.readouterr().out and base.count() == 0


def test_evaluation_rag_hit_et_mrr():
    spec = importlib.util.spec_from_file_location(
        "evaluer_rag", Path(__file__).resolve().parent.parent / "scripts" / "evaluer_rag.py")
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    questions = [{"question": "q1", "source": "nist", "mots_cles": ["contain"]},
                 {"question": "q2", "source": "enisa", "mots_cles": ["ransomware"]}]

    def chercher(q, k):
        if q == "q1":     # pertinent au rang 2
            return [{"text": "autre chose", "source": "nist.pdf", "page": 1},
                    {"text": "How to contain", "source": "nist.pdf", "page": 2}]
        return [{"text": "ransomware", "source": "nist.pdf", "page": 3}]   # bon mot-clé mais mauvais document

    res = ev.evaluer(questions, chercher, k=4)
    assert res["hit_at_k"] == 0.5 and res["mrr"] == 0.25
    assert [d["rang"] for d in res["details"]] == [2, None]
