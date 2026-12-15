package de.galas.spracherkennung

import android.content.Context
import com.k2fsa.sherpa.onnx.WaveReader

data class Testclip(val datei: String, val sprache: String, val text: String)

class GeleseneWelle(val proben: FloatArray, val abtastrate: Int)

fun ladeTestclips(context: Context): List<Testclip> {
    val zeilen = context.assets.open("testaudio/erwartet.tsv").bufferedReader().use { it.readLines() }
    return zeilen.mapNotNull { zeile ->
        if (zeile.isBlank() || zeile.startsWith("datei\t")) return@mapNotNull null
        val teile = zeile.split('\t')
        if (teile.size < 3) return@mapNotNull null
        Testclip(teile[0], teile[1], teile.subList(2, teile.size).joinToString("\t"))
    }
}

fun leseTestwelle(context: Context, datei: String): GeleseneWelle {
    val welle = WaveReader.readWave(context.assets, "testaudio/$datei")
    return GeleseneWelle(welle.samples, welle.sampleRate)
}
