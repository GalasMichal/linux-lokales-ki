package de.galas.spracherkennung

import android.content.Context
import android.content.res.AssetManager
import com.k2fsa.sherpa.onnx.OfflineCohereTranscribeModelConfig
import com.k2fsa.sherpa.onnx.OfflineModelConfig
import com.k2fsa.sherpa.onnx.OfflineQwen3AsrModelConfig
import com.k2fsa.sherpa.onnx.OfflineRecognizerConfig
import com.k2fsa.sherpa.onnx.OfflineWhisperModelConfig
import java.io.File

enum class ModellArt { QWEN3, COHERE, WHISPER }

data class SprachWahl(val kennung: String, val anzeige: String)

data class Modell(
    val id: String,
    val anzeige: String,
    val art: ModellArt,
    val sprachen: List<SprachWahl>,
    val info: String,
)

data class ModellOrt(
    val wurzel: String,
    val ausAssets: Boolean,
    val bytes: Long,
    val whisperStamm: String? = null,
    val whisperInt8: Boolean = false,
    val cohereEndung: String = ".int8.onnx",
)

object Katalog {
    const val PAKET = "de.galas.spracherkennung"
    const val THREADS = 2

    val modelle: List<Modell> = listOf(
        Modell(
            id = "qwen3-asr-0.6b-int8",
            anzeige = "Qwen3-ASR 0.6B INT8",
            art = ModellArt.QWEN3,
            sprachen = listOf(SprachWahl("auto", "Automatisch")),
            info = "Keine Sprachwahl in der Sherpa-API. Deutsch und Polnisch erkennt das Modell selbst.",
        ),
        Modell(
            id = "qwen3-asr-0.6b-int8-rowwise",
            anzeige = "Qwen3-ASR 0.6B INT8 row-wise",
            art = ModellArt.QWEN3,
            sprachen = listOf(SprachWahl("auto", "Automatisch")),
            info = "Community-Export (sakurasui): Decoder row-wise int8, lm_head 4 Bit, ~190 MB weniger RAM.",
        ),
        Modell(
            id = "cohere-transcribe-14lang-int8",
            anzeige = "Cohere Transcribe 14-lang INT8",
            art = ModellArt.COHERE,
            sprachen = listOf(
                SprachWahl("de", "Deutsch"),
                SprachWahl("pl", "Polnisch"),
            ),
            info = "Sprache muss de oder pl sein.",
        ),
        Modell(
            id = "cohere-transcribe-2-nano-compact",
            anzeige = "Cohere Transcribe 2 Nano (compact)",
            art = ModellArt.COHERE,
            sprachen = listOf(
                SprachWahl("de", "Deutsch"),
                SprachWahl("pl", "Polnisch"),
            ),
            info = "Community-Export (douinc) von 2.0-nano, 480 MB. Sprache muss de oder pl sein.",
        ),
        Modell(
            id = "whisper-tiny",
            anzeige = "Whisper tiny",
            art = ModellArt.WHISPER,
            sprachen = listOf(
                SprachWahl("de", "Deutsch"),
                SprachWahl("pl", "Polnisch"),
                SprachWahl("auto", "Automatisch"),
            ),
            info = "Mehrsprachig. Automatisch lässt die Sprache leer, dann schätzt Whisper sie.",
        ),
        Modell(
            id = "whisper-base",
            anzeige = "Whisper base",
            art = ModellArt.WHISPER,
            sprachen = listOf(
                SprachWahl("de", "Deutsch"),
                SprachWahl("pl", "Polnisch"),
                SprachWahl("auto", "Automatisch"),
            ),
            info = "Mehrsprachig, größeres Whisper-Modell.",
        ),
    )

    fun nachId(id: String): Modell? = modelle.firstOrNull { it.id == id }

    fun adbBefehl(id: String): String {
        return "tools/modell-aufs-geraet.sh $id"
    }
}

fun sucheModell(context: Context, modell: Modell, extraPfad: String?): ModellOrt {
    val kandidaten = mutableListOf<Pair<String, Boolean>>()
    if (!extraPfad.isNullOrBlank()) {
        kandidaten.add(extraPfad to false)
    }
    context.getExternalFilesDir(null)?.let { wurzel ->
        kandidaten.add(File(wurzel, "models/${modell.id}").absolutePath to false)
    }
    kandidaten.add(File(context.filesDir, "models/${modell.id}").absolutePath to false)
    kandidaten.add("models/${modell.id}" to true)

    val fehler = StringBuilder()
    for ((pfad, assets) in kandidaten) {
        if (!existiertOrdner(context.assets, pfad, assets)) {
            fehler.append(pfad).append(": nicht vorhanden\n")
            continue
        }
        try {
            return pruefeOrt(context.assets, modell, pfad, assets)
                ?: throw IllegalStateException("unvollständig")
        } catch (ex: IllegalStateException) {
            fehler.append(pfad).append(": ").append(ex.message).append('\n')
        }
    }
    throw IllegalStateException(
        "Modell ${modell.id} nicht gefunden.\n$fehler${Katalog.adbBefehl(modell.id)}",
    )
}

private fun pruefeOrt(
    assets: AssetManager,
    modell: Modell,
    wurzel: String,
    ausAssets: Boolean,
): ModellOrt? {
    if (!existiertOrdner(assets, wurzel, ausAssets)) return null
    return when (modell.art) {
        ModellArt.QWEN3 -> {
            verlange(assets, wurzel, ausAssets, "conv_frontend.onnx")
            verlange(assets, wurzel, ausAssets, "encoder.int8.onnx")
            verlange(assets, wurzel, ausAssets, "decoder.int8.onnx")
            verlange(assets, wurzel, ausAssets, "tokenizer/vocab.json")
            ModellOrt(wurzel, ausAssets, groesse(assets, wurzel, ausAssets))
        }
        ModellArt.COHERE -> {
            // 14-lang-Export: *.int8.onnx, 2-nano-compact: *.onnx (int4/int8 in den .data-Dateien)
            val endung = if (existiertDatei(assets, wurzel.trimEnd('/') + "/encoder.int8.onnx", ausAssets)) {
                ".int8.onnx"
            } else {
                ".onnx"
            }
            verlange(assets, wurzel, ausAssets, "encoder$endung")
            verlange(assets, wurzel, ausAssets, "encoder$endung.data")
            verlange(assets, wurzel, ausAssets, "decoder$endung")
            verlange(assets, wurzel, ausAssets, "tokens.txt")
            ModellOrt(wurzel, ausAssets, groesse(assets, wurzel, ausAssets), cohereEndung = endung)
        }
        ModellArt.WHISPER -> whisperOrt(assets, wurzel, ausAssets)
    }
}

private fun whisperOrt(assets: AssetManager, wurzel: String, ausAssets: Boolean): ModellOrt {
    val namen = liste(assets, wurzel, ausAssets)
    val encoder = namen
        .filter { it.endsWith(".onnx") && it.contains("encoder") && !it.endsWith(".data") }
        .sortedBy { if ("int8" in it) 0 else 1 }
        .firstOrNull()
        ?: throw IllegalStateException("Whisper-Encoder fehlt")
    val int8 = "int8" in encoder
    val stamm = encoder
        .removeSuffix(".onnx")
        .removeSuffix(".int8")
        .removeSuffix("-encoder")
    val decoderName = if (int8) "$stamm-decoder.int8.onnx" else "$stamm-decoder.onnx"
    val tokensName = "$stamm-tokens.txt"
    verlange(assets, wurzel, ausAssets, decoderName)
    verlange(assets, wurzel, ausAssets, tokensName)
    return ModellOrt(wurzel, ausAssets, groesse(assets, wurzel, ausAssets), stamm, int8)
}

fun erkennerKonfig(modell: Modell, ort: ModellOrt, sprache: String): OfflineRecognizerConfig {
    val basis = ort.wurzel.trimEnd('/')
    val konfig = OfflineRecognizerConfig()
    val modelle = OfflineModelConfig()
    modelle.numThreads = Katalog.THREADS
    modelle.debug = false
    modelle.provider = "cpu"
    when (modell.art) {
        ModellArt.QWEN3 -> {
            val qwen = OfflineQwen3AsrModelConfig()
            qwen.convFrontend = "$basis/conv_frontend.onnx"
            qwen.encoder = "$basis/encoder.int8.onnx"
            qwen.decoder = "$basis/decoder.int8.onnx"
            qwen.tokenizer = "$basis/tokenizer"
            modelle.qwen3Asr = qwen
            modelle.tokens = ""
        }
        ModellArt.COHERE -> {
            val spracheFest = if (sprache == "de" || sprache == "pl") sprache else "de"
            val cohere = OfflineCohereTranscribeModelConfig()
            cohere.encoder = "$basis/encoder${ort.cohereEndung}"
            cohere.decoder = "$basis/decoder${ort.cohereEndung}"
            cohere.language = spracheFest
            cohere.usePunct = true
            cohere.useItn = true
            modelle.cohereTranscribe = cohere
            modelle.tokens = "$basis/tokens.txt"
        }
        ModellArt.WHISPER -> {
            val stamm = ort.whisperStamm ?: error("Whisper-Stamm fehlt")
            val endung = if (ort.whisperInt8) ".int8.onnx" else ".onnx"
            val whisper = OfflineWhisperModelConfig()
            whisper.encoder = "$basis/$stamm-encoder$endung"
            whisper.decoder = "$basis/$stamm-decoder$endung"
            whisper.language = if (sprache == "auto") "" else sprache
            whisper.task = "transcribe"
            whisper.tailPaddings = 300
            modelle.whisper = whisper
            modelle.tokens = "$basis/$stamm-tokens.txt"
            modelle.modelType = "whisper"
        }
    }
    konfig.modelConfig = modelle
    return konfig
}

/** Cohere kann kein auto. Beim WAV-Test gilt dann die Sprache der Datei. */
fun spracheFuerLauf(modell: Modell, gewuenscht: String, dateiSprache: String?): String {
    if (modell.art == ModellArt.QWEN3) return "auto"
    if (modell.art == ModellArt.COHERE && (gewuenscht == "auto" || gewuenscht.isBlank())) {
        val ausDatei = dateiSprache ?: "de"
        return if (ausDatei == "pl") "pl" else "de"
    }
    if (gewuenscht == "de" || gewuenscht == "pl" || gewuenscht == "auto") return gewuenscht
    return modell.sprachen.first().kennung
}

private fun verlange(assets: AssetManager, wurzel: String, ausAssets: Boolean, relativ: String) {
    val pfad = wurzel.trimEnd('/') + "/" + relativ
    if (!existiertDatei(assets, pfad, ausAssets)) {
        throw IllegalStateException("Datei fehlt: $relativ")
    }
}

private fun existiertOrdner(assets: AssetManager, pfad: String, ausAssets: Boolean): Boolean {
    if (!ausAssets) return File(pfad).isDirectory
    return assets.list(pfad)?.isNotEmpty() == true
}

private fun existiertDatei(assets: AssetManager, pfad: String, ausAssets: Boolean): Boolean {
    if (!ausAssets) return File(pfad).isFile
    return try {
        assets.open(pfad).close()
        true
    } catch (_: Exception) {
        false
    }
}

private fun liste(assets: AssetManager, pfad: String, ausAssets: Boolean): List<String> {
    if (!ausAssets) return File(pfad).list()?.toList().orEmpty()
    return assets.list(pfad)?.toList().orEmpty()
}

private fun groesse(assets: AssetManager, wurzel: String, ausAssets: Boolean): Long {
    if (!ausAssets) {
        return File(wurzel).walkTopDown().filter { it.isFile }.sumOf { it.length() }
    }
    var summe = 0L
    val stapel = ArrayDeque<String>()
    stapel.add(wurzel)
    while (stapel.isNotEmpty()) {
        val aktuell = stapel.removeFirst()
        val kinder = assets.list(aktuell)
        if (kinder.isNullOrEmpty()) {
            val laenge = assetLaenge(assets, aktuell)
            if (laenge < 0) return -1L
            summe += laenge
        } else {
            for (kind in kinder) stapel.add("$aktuell/$kind")
        }
    }
    return summe
}

private fun assetLaenge(assets: AssetManager, pfad: String): Long {
    return try {
        assets.openFd(pfad).use { it.length }
    } catch (_: Exception) {
        -1L
    }
}
