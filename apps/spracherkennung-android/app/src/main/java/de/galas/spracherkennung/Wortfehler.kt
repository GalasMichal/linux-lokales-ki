package de.galas.spracherkennung

import java.util.Locale
import kotlin.math.min

/** Einfache Wortfehlerrate: Levenshtein auf Wörtern, geteilt durch die Referenzlänge. */
object Wortfehler {
    fun rate(erwartet: String, erkannt: String): Double {
        val referenz = woerter(erwartet)
        val hypothese = woerter(erkannt)
        if (referenz.isEmpty()) {
            return if (hypothese.isEmpty()) 0.0 else 1.0
        }
        return levenshtein(referenz, hypothese).toDouble() / referenz.size
    }

    fun woerter(text: String): List<String> {
        val sauber = text.lowercase(Locale.ROOT)
            .replace(Regex("[^\\p{L}\\p{Nd}]+"), " ")
            .trim()
        if (sauber.isEmpty()) return emptyList()
        return sauber.split(Regex("\\s+"))
    }

    private fun levenshtein(a: List<String>, b: List<String>): Int {
        var vorher = IntArray(b.size + 1) { it }
        var aktuell = IntArray(b.size + 1)
        for (i in 1..a.size) {
            aktuell[0] = i
            for (j in 1..b.size) {
                val kosten = if (a[i - 1] == b[j - 1]) 0 else 1
                aktuell[j] = min(
                    aktuell[j - 1] + 1,
                    min(vorher[j] + 1, vorher[j - 1] + kosten),
                )
            }
            val tausch = vorher
            vorher = aktuell
            aktuell = tausch
        }
        return vorher[b.size]
    }
}
