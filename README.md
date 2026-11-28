# LLeakM — pakiet do *Applied Sciences*

Osobne repozytorium ze zgłoszeniem do *Applied Sciences* (MDPI), sekcja Computing and Artificial Intelligence, numer specjalny „Recent Advances in Security and Privacy Protection for Large Language Models” (ISSN 2076-3417, termin 20 kwietnia 2027).

Historia publiczna wcześniejszego kodu zostaje pod adresem <https://github.com/jackaugustyn/LLeakM>. To repozytorium jest pod adresem <https://github.com/jackaugustyn/LLeakM_ApplSciences>. Nazwa pliku z archiwum rekonstrukcji nie jest DOI.

Artykuł opisuje kontrolowany pomiar długości z logów aplikacji. Nie jest odtwarzaniem granic tokenów z ruchu TLS, HTTP/2 ani QUIC.

## Co zgłosić

| Plik | Rola |
|---|---|
| `article1/template.pdf` | Bieżący artykuł, skompilowany z `article1/template.tex` |
| `article1/COVER_LETTER.md` | List do redakcji, zgodny z tym PDF |
| `article1/supplement/LLeakM-S2-EOS-20261102-v1.tar.gz` | Zamrożone rekonstrukcje. Plik ma 130 MB, więc jest załącznikiem wydania, a nie obiektem w historii gita |
| `article1/supplement/LLeakM-S3-Paired-Contrasts-20261107-v1/paired_contrasts.pdf` | Szesnaście testów sparowanych dla kontroli śladu i zmian ramkowania |

W systemie czasopisma zostają jeszcze deklaracje autorów, potwierdzenie końcowego PDF przez obu autorów, opłata APC albo zwolnienie oraz decyzja o publicznym archiwum. Tych kroków to repozytorium nie wykonuje.

## Co jest w artykule

`article1/template.tex` podaje **6000** rekonstrukcji:

| Eksperyment | N |
|---|---:|
| Pięć modeli, archiwalne referencje | 1500 |
| TinyLlama i Phi-3.5-mini, referencje z dekodowania całej sekwencji | 600 |
| Kontrole śladu, pilot 96 tokenów | 240 |
| Pięć zmian ramkowania, ten sam pilot | 360 |
| MAP, pięć ziaren dekodera, pierwszy segment | 3300 |

Średnie φ pięciu serii archiwalnych wynoszą 0,5092–0,5768. TinyLlama ma 0,4677, Phi-3.5-mini 0,5269.

## Układ

```text
app.py                         serwer SSE, jeden token na zdarzenie
client.py                      przykładowy klient
weiss_reconstruction.py        rekonstruktor T5
experiment_validation/prompts  300 promptów
experiment_validation/scripts  zbieranie i starsze analizy
experiment_validation/tests    testy selektora, długości i protokołu
experiment_validation/selector_eos_20261101
    PROTOKOL.md                jak wykonano kampanię 6600 rekonstrukcji
    validation/                księgi, z których powstają tabele i rysunek
    article_revision_20261102  generatory rysunku i tabel, tokenizery T5
article1/                      manuskrypt, klasa MDPI, rysunek i zapisane wyniki
```

Wagi modeli nie są dołączone. Katalogi robocze kampanii (`samples.jsonl`, logi, ślady źródłowe) są w archiwum rekonstrukcji, a nie drugi raz obok niego.

Artykuł nie nazywa tych plików. Odsyła do tego repozytorium.

## Zapisane rekonstrukcje

Plik `LLeakM-S2-EOS-20261102-v1.tar.gz` powstał 2 listopada 2026 i ma 130 MB. GitHub nie przyjmuje pojedynczego pliku powyżej 100 MB, więc archiwum jest załącznikiem wydania repozytorium, a nie częścią klonu. Skrót SHA-256 zostaje w `article1/supplement/LLeakM-S2-EOS-20261102-v1.tar.gz.sha256`. Archiwum trzyma powiązania źródeł, referencje, ziarna, wejścia enkodera, wygenerowanych kandydatów i zapis, który kandydat został wybrany. Są w nim też identyfikatory tokenów ofiar, logi źródłowe, sprawdzenia referencji, kod analizy i manifest SHA-256. Weryfikator na procesorze sprawdza skróty plików, kompletność, kosinusy słów i wybór ograniczony do pierwszego EOS. Nie ładuje wag.

Kampania w tym archiwum ma 86 788 wywołań dekodera i 253 764 kandydatów, łącznie **6600** rekonstrukcji. Artykuł opisuje 6000. Dodatkowe 600 to archiwalne serie TinyLlamy i Phi-3.5-mini, których tekst artykułu nie podaje. Manuskrypt spakowany w środku jest stanem z 2 listopada. Obowiązuje `article1/template.tex` z tego katalogu.

Dokładne powtórzenie inferencji wymaga przypiętych checkpointów i zapisanego środowiska. Kod w repozytorium zawiera wyprowadzenie ziaren, kolejność agregacji bootstrapu i pochodzenie modeli.

## Testy sparowane

Plik `article1/supplement/LLeakM-S3-Paired-Contrasts-20261107-v1/paired_contrasts.pdf` oraz `paired_contrasts.csv` zawierają szesnaście kontrastów z pilotów 96-tokenowych. Każda różnica to warunek minus jego własna linia bazowa. Kontrole używają śladu `real`, zmiany ramkowania używają `baseline`. Te dwie linie bazowe mają różne ziarna dekodera. Parowanie jest po modelu i zapisanym indeksie promptu, przy 30 parach w każdym kontraście.

Sześć kontroli i dziesięć zmian ramkowania to osobne rodziny Holma. Po korekcie istotne są cztery kontrole i wszystkie dziesięć zmian ramkowania. Oba kontrasty `cross_prompt` mają p Holma 0,1169. Przedział dla średniej różnicy jest percentylowym bootstrapem 10 000 replik i nie jest korygowany za liczbę testów. Definicja rang, wariancji i ziaren jest w `README.md` tego katalogu. Do złożenia tabeli nie było nowych wywołań modeli.

## Kompilacja artykułu

Potrzebny jest TeX Live z klasą z `article1/Definitions/` (jest w tym katalogu) oraz `latexmk`.

```bash
cd article1
latexmk -pdf -interaction=nonstopmode template.tex
```

Wynik to `article1/template.pdf`. Ostrzeżenie hyperref o `\phi` w abstrakcie nie przerywa kompilacji: znaki matematyczne nie wchodzą do metadanych PDF.

## Rysunek z zapisanych ksiąg

Bez GPU, bez wag i bez ponownego liczenia bootstrapu. Źródłem są trzy pliki w `experiment_validation/selector_eos_20261101/validation/`: `main_fresh_factledger.json`, `secondary_audit.json` i `paired_detokenization_score_contrast.json`.

```bash
python3 experiment_validation/selector_eos_20261101/article_revision_20261102/generate_figures.py
```

Potrzebne są NumPy i Matplotlib. Skrypt zapisuje `article1/figures/eos_model_results.pdf` (pięć serii z artykułu) oraz `eos_defense_tradeoff.pdf`. Artykuł wstawia tylko pierwszy z tych plików. Przedziały na rysunku są odczytane z ksiąg, a nie liczone od nowa.

`regenerate_tables.py` w tym samym katalogu składa `tables.tex` z pełnej księgi kampanii, łącznie z seriami, których bieżący artykuł nie drukuje. Nie nadpisuje `template.tex`.

`check_manuscript_numbers.py` sprawdza starszy, trzynastotabelowy układ manuskryptu. Nie służy do kontroli obecnego `template.tex`.

## Sprawdzenie archiwum rekonstrukcji

Suma SHA-256 jest w repozytorium. Samo archiwum pobiera się z wydania <https://github.com/jackaugustyn/LLeakM_ApplSciences/releases> i kładzie obok pliku ze skrótem.

```bash
cd article1/supplement
sha256sum -c LLeakM-S2-EOS-20261102-v1.tar.gz.sha256
mkdir -p /tmp/LLeakM-S2
tar -xzf LLeakM-S2-EOS-20261102-v1.tar.gz -C /tmp/LLeakM-S2
python3 /tmp/LLeakM-S2/LLeakM-S2-EOS-20261102-v1/verify_supplement.py
```

Weryfikator używa biblioteki standardowej Pythona 3.10 albo nowszej. Sprawdza hashe, kompletność, kosinusy słów i wybór kandydata do pierwszego EOS. Nie ładuje wag. Opis zakresu jest w `README.md` wewnątrz archiwum.

Dodatkowe sprawdzenie kodów tokenów wymaga `tokenizers==0.20.3` i flagi `--tokenizers`. Korzysta z plików w `pinned_tokenizers/` kopii archiwum i niczego nie pobiera. W tym repozytorium te same pliki leżą też w `experiment_validation/selector_eos_20261101/article_revision_20261102/pinned_tokenizers/`.

## Ponowne złożenie testów sparowanych

`paired_contrasts.pdf` jest już zbudowane. Powtórzenie liczy szesnaście kontrastów z zapisanych pilotów. Skrypt przerywa pracę, gdy skrót pliku źródłowego różni się od zamrożonego.

```bash
python3 article1/supplement/LLeakM-S3-Paired-Contrasts-20261107-v1/generate_paired_contrasts.py \
  --source-root /tmp/LLeakM-S2/LLeakM-S2-EOS-20261102-v1 \
  --output-dir /tmp/LLeakM-S3-repro
```

Potrzebne są NumPy i SciPy. PDF z wygenerowanego TeX-a składa się `pdflatex` dwa razy. Szczegóły definicji testu są w `README.md` katalogu S3.

## Testy kodu

Z katalogu głównego. Część testów importuje PyTorch i Transformers z `requirements.txt`.

```bash
python3 -m unittest discover -s experiment_validation/tests -v
```

Testy sprawdzają selektor, długości z logu i protokół. Nie odtwarzają kampanii. W tym drzewie przechodzą wszystkie poza `test_actual_3900_inventory_and_map_common_seeds`. Ten jeden test buduje inwentarz 3900 rekordów z `experiment_validation/results/` i z plików `logs/<run-id>.json`. Oba katalogi są w archiwum rekonstrukcji, a nie w kopii roboczej. Moduł, którego używa ten plik testowy, leży w `experiment_validation/revalidation_20261031/secondary/rerun_secondary.py`.

## Ponowne liczenie modeli

Kampania nie generowała odpowiedzi ofiar od nowa. Rekonstruktor czytał zamrożone długości i referencje. Protokół, rewizje checkpointów T5 i kolejność etapów są w `experiment_validation/selector_eos_20261101/PROTOKOL.md`. Kolejka jest opisana w `queue_plan.json`. `launch_campaign.py` nie uruchamia jej drugi raz, gdy zapisany status mówi, że praca jest skończona.

Nowe próbkowanie T5 wymaga tych samych checkpointów, ziaren i stosu programów. Zapisane rekordy w archiwum rekonstrukcji są dowodem użytym w artykule. Świeże losowanie, nawet z tym samym kodem, nie zastępuje tego archiwum.

Serwer długości do nowych zapytań:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Model ofiary ustawia `MODEL_ID`. Wagi pobierają się z Hugging Face. To jest osobny pomiar, a nie odtworzenie tabel z artykułu.

## Licencja

Kod jest na licencji MIT (`LICENSE`). Przy użyciu kodu, promptów albo zapisów prosimy o cytowanie manuskryptu. Metadane są w `CITATION.cff`.
