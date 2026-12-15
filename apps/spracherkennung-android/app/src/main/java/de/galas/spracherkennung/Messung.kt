package de.galas.spracherkennung

import android.content.Context
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

data class Messzeile(
    val modell: String,
    val sprache: String,
    val quelle: String,
    val ladezeitMs: Long,
    val audioMs: Long,
    val erkennungszeitMs: Long,
    val pssKb: Int,
    val apkBytes: Long,
    val modellBytes: Long,
    val wer: Double?,
    val erwartet: String,
    val erkannt: String,
) {
    val echtzeitfaktor: Double
        get() = if (audioMs <= 0L) 0.0 else erkennungszeitMs.toDouble() / audioMs.toDouble()

    fun text(): String {
        val werText = wer?.let { String.format(Locale.US, "%.3f", it) } ?: "-"
        return buildString {
            append("Ladezeit ").append(ladezeitMs).append(" ms\n")
            append("Audio ").append(audioMs).append(" ms\n")
            append("Erkennung ").append(erkennungszeitMs).append(" ms\n")
            append("Echtzeitfaktor ").append(String.format(Locale.US, "%.3f", echtzeitfaktor)).append('\n')
            append("PSS ").append(pssKb).append(" KB\n")
            append("APK ").append(apkBytes).append(" Bytes\n")
            append("Modell ").append(modellBytes).append(" Bytes\n")
            append("Wortfehlerrate ").append(werText)
        }
    }
}

object Messung {
    const val CSV = "messungen.csv"
    const val LAUF = "wavtest-letzter-lauf.txt"

    fun ordner(context: Context): File {
        val extern = context.getExternalFilesDir(null)
        return extern ?: context.filesDir
    }

    fun csvDatei(context: Context): File = File(ordner(context), CSV)

    fun laufDatei(context: Context): File = File(ordner(context), LAUF)

    fun anhaengen(context: Context, zeile: Messzeile) {
        val text = zeile.csv()
        anDatei(csvDatei(context), text)
        val intern = File(context.filesDir, CSV)
        if (intern.absolutePath != csvDatei(context).absolutePath) {
            anDatei(intern, text)
        }
    }

    fun schreibeLauf(context: Context, text: String) {
        laufDatei(context).parentFile?.mkdirs()
        laufDatei(context).writeText(text)
        val intern = File(context.filesDir, LAUF)
        if (intern.absolutePath != laufDatei(context).absolutePath) {
            intern.writeText(text)
        }
    }

    private fun anDatei(datei: File, zeile: String) {
        datei.parentFile?.mkdirs()
        val neu = !datei.exists() || datei.length() == 0L
        datei.appendText(if (neu) kopf() + zeile else zeile)
    }

    private fun kopf(): String {
        return "zeit,modell,sprache,quelle,ladezeit_ms,audio_ms,erkennungszeit_ms," +
            "echtzeitfaktor,pss_kb,apk_bytes,modell_bytes,wer,erwartet,erkannt\n"
    }
}

private fun Messzeile.csv(): String {
    val zeit = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.US).format(Date())
    val werText = wer?.let { String.format(Locale.US, "%.4f", it) } ?: ""
    val felder = listOf(
        zeit,
        modell,
        sprache,
        quelle,
        ladezeitMs.toString(),
        audioMs.toString(),
        erkennungszeitMs.toString(),
        String.format(Locale.US, "%.4f", echtzeitfaktor),
        pssKb.toString(),
        apkBytes.toString(),
        modellBytes.toString(),
        werText,
        erwartet,
        erkannt,
    )
    return felder.joinToString(",") { csvFeld(it) } + "\n"
}

private fun csvFeld(wert: String): String {
    val braucht = wert.any { it == ',' || it == '"' || it == '\n' || it == '\r' }
    val escaped = wert.replace("\"", "\"\"")
    return if (braucht) "\"$escaped\"" else escaped
}
