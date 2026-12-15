package de.galas.spracherkennung

import android.app.ActivityManager
import android.content.Context
import android.os.Process
import com.k2fsa.sherpa.onnx.OfflineRecognizer
import java.io.File

class GeladenesModell(
    val modell: Modell,
    val ort: ModellOrt,
    val erkenner: OfflineRecognizer,
    val ladezeitMs: Long,
    var sprache: String,
) {
    fun spracheSetzen(neu: String) {
        if (neu == sprache) return
        erkenner.setConfig(erkennerKonfig(modell, ort, neu))
        sprache = neu
    }

    fun erkenne(proben: FloatArray, abtastrate: Int): String {
        val strom = erkenner.createStream()
        var text = ""
        strom.use {
            it.acceptWaveform(proben, abtastrate)
            erkenner.decode(it)
            text = erkenner.getResult(it).text.trim()
        }
        return text
    }

    fun schliessen() {
        erkenner.release()
    }
}

fun modellLaden(context: Context, modell: Modell, ort: ModellOrt, sprache: String): GeladenesModell {
    val anfang = System.nanoTime()
    val erkenner = if (ort.ausAssets) {
        OfflineRecognizer(context.assets, erkennerKonfig(modell, ort, sprache))
    } else {
        OfflineRecognizer(null, erkennerKonfig(modell, ort, sprache))
    }
    val dauer = (System.nanoTime() - anfang) / 1_000_000L
    return GeladenesModell(modell, ort, erkenner, dauer, sprache)
}

fun pssKilobyte(context: Context): Int {
    val verwaltung = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
    val info = verwaltung.getProcessMemoryInfo(intArrayOf(Process.myPid()))
    return info[0].totalPss
}

fun apkBytes(context: Context): Long = File(context.applicationInfo.sourceDir).length()

fun audioMillisekunden(proben: Int, abtastrate: Int): Long {
    if (abtastrate <= 0) return 0L
    return proben * 1000L / abtastrate
}
