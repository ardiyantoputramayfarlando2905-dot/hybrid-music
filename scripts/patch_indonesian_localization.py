#!/usr/bin/env python3
"""Complete the identified Indonesian Android and Compose string fallbacks."""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def update_strings(path: Path, translations: dict[str, str]) -> None:
    xml = path.read_text(encoding="utf-8")
    for key, value in translations.items():
        pattern = re.compile(
            rf'(<string name="{re.escape(key)}"[^>]*>)(.*?)(</string>)',
            re.DOTALL,
        )
        xml, count = pattern.subn(
            lambda match: f"{match.group(1)}{value}{match.group(3)}",
            xml,
            count=1,
        )
        if count != 1:
            raise SystemExit(
                f"{path}: expected exactly one resource named {key}; found {count}"
            )
    ET.fromstring(xml)
    path.write_text(xml, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: patch_indonesian_localization.py <BitChord checkout>")
    root = Path(sys.argv[1]).resolve()

    app_strings = root / "app/src/main/res/values-id/strings.xml"
    update_strings(
        app_strings,
        {
            "lyrics_offset": "Penyesuaian waktu lirik",
            "settings_search_hint": "Cari pengaturan",
            "settings_search_empty": "Tidak ada pengaturan yang cocok dengan “%1$s”",
            "hide_home_videos": "Sembunyikan video dari Beranda",
            "hide_home_videos_subtitle": "Bagian yang hanya berisi video juga disembunyikan. Video tetap muncul di hasil pencarian, halaman artis, dan playlist.",
            "hide_top_picks": "Sembunyikan Pilihan Teratas untuk Anda",
            "hide_home_moods": "Sembunyikan Temukan Suasana Hati",
            "square_video_thumbnails_subtitle": "Tampilkan video musik dalam bentuk kotak di semua halaman, termasuk pemutar.",
            "prefer_music_only": "Ganti video musik dengan trek audio",
            "prefer_music_only_subtitle": "Putar trek audio, bukan videonya. Coba add-on yang terpasang terlebih dahulu, lalu versi audio YouTube Music; trek antrean berikutnya juga disiapkan lebih awal.",
            "equalizer_footer": "Atur karakter suara di dalam Hybrid Music sebelum diteruskan ke sistem.",
            "equalizer_manual": "Manual",
            "equalizer_broad_footer": "Geser ke kiri untuk suara lebih hangat dan ke kanan untuk suara lebih cerah; geser ke bawah untuk mengurangi frekuensi tengah dan ke atas untuk menonjolkannya. Mode lebar menyesuaikan rentang frekuensi yang luas sekaligus.",
            "equalizer_focused_footer": "Geser ke kiri untuk suara lebih hangat dan ke kanan untuk suara lebih cerah; geser ke bawah untuk mengurangi frekuensi tengah dan ke atas untuk menonjolkannya. Mode fokus bekerja pada rentang lebih sempit sehingga pengaruhnya pada area sekitar lebih kecil.",
            "equalizer_bands_footer": "Menggeser satu pita frekuensi akan melepas preset, lalu kurva suara menjadi pengaturan kustom.",
            "equalizer_reset": "Atur ulang semua pita frekuensi",
            "equalizer_balance_footer": "Menggeser keseimbangan suara ke satu telinga dengan mengecilkan suara di telinga lainnya.",
            "system_equalizer": "Equalizer sistem",
            "system_equalizer_subtitle": "Panel equalizer bawaan perangkat",
            "system_equalizer_footer": "Bekerja setelah equalizer Hybrid Music dan memengaruhi seluruh sesi audio. Mengaktifkan keduanya berarti keduanya diterapkan.",
            "eq_preset_bass_boost": "Tingkatkan bass",
            "eq_preset_bass_cut": "Kurangi bass",
            "eq_preset_treble_boost": "Tingkatkan treble",
            "eq_preset_treble_cut": "Kurangi treble",
            "eq_preset_custom": "Kustom",
            "translation_language": "Bahasa terjemahan",
            "translation_language_description": "Bahasa tujuan yang digunakan tombol terjemahan untuk menerjemahkan lirik.",
            "translation_language_app_default": "Bahasa aplikasi",
            "translation_language_subtitle": "Mengikuti bahasa aplikasi",
            "search_languages": "Cari bahasa",
            "no_languages_match": "Tidak ada bahasa yang cocok",
            "cast_dialog_subtitle": "Putar melalui Chromecast atau speaker Google Cast",
            "cast_searching_hint": "Ponsel dan perangkat penerima harus terhubung ke jaringan Wi-Fi yang sama.",
            "cast_track_unsupported": "Trek ini tidak dapat diputar melalui Cast",
            "cast_connect_failed": "Tidak dapat terhubung ke perangkat penerima",
            "pipeline_track_info": "Info trek",
            "pipeline_output_device": "Perangkat keluaran",
            "pipeline_source": "Sumber",
            "pipeline_sample_rate": "Frekuensi sampel",
            "pipeline_io_rate": "Laju I/O",
            "pipeline_quality": "Kualitas",
        },
    )

    shared_strings = (
        root / "sharedUi/src/commonMain/composeResources/values-id/strings.xml"
    )
    update_strings(
        shared_strings,
        {
            "data_saver": "Hemat data",
            "decrease_lyrics_offset": "Kurangi penyesuaian waktu lirik",
            "increase_lyrics_offset": "Tambah penyesuaian waktu lirik",
            "lyrics_offset": "Penyesuaian waktu lirik",
            "lyrics_offset_description": "Nilai positif menunda tampilan lirik; nilai negatif mempercepatnya.",
            "lyrics_offset_reset": "Atur ulang",
            "medium_quality": "Kualitas sedang",
            "open_lyrics": "Buka lirik",
            "played_by": "Diputar oleh %1$s",
            "playing_from": "Diputar dari %1$s",
            "this_phone": "Ponsel ini",
        },
    )

    print("PASS: Indonesian Android and shared Compose fallback strings were updated.")
    print("PASS: Both modified XML resource files parse successfully.")
    print("NOTE: Product and protocol names such as YouTube Music, Chromecast and Cast remain proper names.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
