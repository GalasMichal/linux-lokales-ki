package de.galas.spracherkennung

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Bundle
import android.util.Log
import android.view.MotionEvent
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.Spinner
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import java.util.Locale
import java.util.concurrent.Executors

class MainActivity : AppCompatActivity() {
    private val ausfuehrung = Executors.newSingleThreadExecutor()
    private val abtastrate = 16_000
    private val pcm = ArrayList<Short>(abtastrate * 5)

    @Volatile
    private var aufnahmeAktiv = false
    private var audioRecord: AudioRecord? = null
    private var aufnahmeThread: Thread? = null
    private var beschaeftigt = false

    private lateinit var spinnerModell: Spinner
    private lateinit var spinnerSprache: Spinner
    private lateinit var buttonAufnahme: Button
    private lateinit var buttonHalten: Button
    private lateinit var buttonWav: Button
    private lateinit var textStatus: TextView
    private lateinit var textErkannt: TextView
    private lateinit var textErwartet: TextView
    private lateinit var textMessung: TextView

    private val mikroErlaubnis = registerForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { erlaubt ->
        if (erlaubt) starteAufnahme() else zeigeStatus("Mikrofon nicht erlaubt.")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        spinnerModell = findViewById(R.id.spinnerModell)
        spinnerSprache = findViewById(R.id.spinnerSprache)
        buttonAufnahme = findViewById(R.id.buttonAufnahme)
        buttonHalten = findViewById(R.id.buttonHalten)
        buttonWav = findViewById(R.id.buttonWav)
        textStatus = findViewById(R.id.textStatus)
        textErkannt = findViewById(R.id.textErkannt)
        textErwartet = findViewById(R.id.textErwartet)
        textMessung = findViewById(R.id.textMessung)

        spinnerModell.adapter = ArrayAdapter(
            this,
            android.R.layout.simple_spinner_dropdown_item,
            Katalog.modelle.map { it.anzeige },
        )
        spinnerModell.setSelection(0)
        spracheAktualisieren()
        spinnerModell.einfacheAuswahl { spracheAktualisieren() }

        buttonAufnahme.setOnClickListener {
            if (aufnahmeAktiv) stoppeUndErkenne() else frageMikroUndStarte()
        }
        buttonHalten.setOnTouchListener { _, ereignis ->
            when (ereignis.action) {
                MotionEvent.ACTION_DOWN -> {
                    frageMikroUndStarte()
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    if (aufnahmeAktiv) stoppeUndErkenne()
                    true
                }
                else -> false
            }
        }
        buttonWav.setOnClickListener {
            starteWavTest(gewaehltesModell().id, gewaehlteSprache(), null)
        }
        vielleichtWavTest(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        vielleichtWavTest(intent)
    }

    override fun onDestroy() {
        aufnahmeAktiv = false
        audioRecord?.release()
        audioRecord = null
        ausfuehrung.shutdown()
        super.onDestroy()
    }

    private fun vielleichtWavTest(intent: Intent?) {
        if (intent?.getBooleanExtra("wavtest", false) != true) return
        intent.removeExtra("wavtest")
        val modell = intent.getStringExtra("modell") ?: gewaehltesModell().id
        val sprache = intent.getStringExtra("sprache") ?: "auto"
        val pfad = intent.getStringExtra("modell_pfad")
        spinnerAuf(modell, sprache)
        starteWavTest(modell, sprache, pfad)
    }

    private fun spinnerAuf(modellId: String, sprache: String) {
        val index = Katalog.modelle.indexOfFirst { it.id == modellId }
        if (index >= 0) spinnerModell.setSelection(index)
        spracheAktualisieren()
        val sprachen = gewaehltesModell().sprachen
        val sprachIndex = sprachen.indexOfFirst { it.kennung == sprache }
        if (sprachIndex >= 0) spinnerSprache.setSelection(sprachIndex)
    }

    private fun spracheAktualisieren() {
        val modell = gewaehltesModell()
        val vorher = if (::spinnerSprache.isInitialized && spinnerSprache.adapter != null) {
            gewaehlteSprache()
        } else {
            modell.sprachen.first().kennung
        }
        spinnerSprache.adapter = ArrayAdapter(
            this,
            android.R.layout.simple_spinner_dropdown_item,
            modell.sprachen.map { it.anzeige },
        )
        val index = modell.sprachen.indexOfFirst { it.kennung == vorher }
        spinnerSprache.setSelection(if (index >= 0) index else 0)
        zeigeStatus(modell.info)
    }

    private fun gewaehltesModell(): Modell {
        val index = spinnerModell.selectedItemPosition.coerceAtLeast(0)
        return Katalog.modelle[index]
    }

    private fun gewaehlteSprache(): String {
        val modell = gewaehltesModell()
        val index = spinnerSprache.selectedItemPosition
        if (index < 0 || index >= modell.sprachen.size) return modell.sprachen.first().kennung
        return modell.sprachen[index].kennung
    }

    private fun frageMikroUndStarte() {
        if (beschaeftigt || aufnahmeAktiv) return
        val erlaubt = ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
        if (erlaubt == PackageManager.PERMISSION_GRANTED) {
            starteAufnahme()
        } else {
            mikroErlaubnis.launch(Manifest.permission.RECORD_AUDIO)
        }
    }

    private fun starteAufnahme() {
        if (beschaeftigt || aufnahmeAktiv) return
        val puffergroesse = AudioRecord.getMinBufferSize(
            abtastrate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
        )
        if (puffergroesse <= 0) {
            zeigeStatus("Mikrofon-Puffer nicht verfügbar.")
            return
        }
        val rekorder = AudioRecord(
            MediaRecorder.AudioSource.MIC,
            abtastrate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            puffergroesse * 2,
        )
        if (rekorder.state != AudioRecord.STATE_INITIALIZED) {
            rekorder.release()
            zeigeStatus("Mikrofon ließ sich nicht öffnen.")
            return
        }
        synchronized(pcm) { pcm.clear() }
        audioRecord = rekorder
        aufnahmeAktiv = true
        buttonAufnahme.text = getString(R.string.aufnahme_stop)
        zeigeStatus("Aufnahme läuft.")
        rekorder.startRecording()
        aufnahmeThread = Thread {
            val puffer = ShortArray(puffergroesse)
            while (aufnahmeAktiv) {
                val gelesen = rekorder.read(puffer, 0, puffer.size)
                if (gelesen < 0) break
                synchronized(pcm) {
                    for (i in 0 until gelesen) pcm.add(puffer[i])
                    if (pcm.size > abtastrate * 30) aufnahmeAktiv = false
                }
            }
        }.also { it.start() }
    }

    private fun stoppeUndErkenne() {
        if (!aufnahmeAktiv) return
        aufnahmeAktiv = false
        aufnahmeThread?.join(2_000)
        aufnahmeThread = null
        audioRecord?.run {
            try {
                stop()
            } catch (_: IllegalStateException) {
            }
            release()
        }
        audioRecord = null
        buttonAufnahme.text = getString(R.string.aufnahme_start)
        val proben = synchronized(pcm) {
            FloatArray(pcm.size) { index -> pcm[index] / 32768.0f }
        }
        if (proben.size < abtastrate / 5) {
            zeigeStatus("Aufnahme zu kurz.")
            return
        }
        val modell = gewaehltesModell()
        val sprache = gewaehlteSprache()
        setzeBeschaeftigt(true)
        zeigeStatus("Erkenne ${modell.anzeige} …")
        ausfuehrung.execute {
            var geladen: GeladenesModell? = null
            try {
                val ort = sucheModell(this, modell, null)
                val effektiv = spracheFuerLauf(modell, sprache, null)
                if (modell.art == ModellArt.COHERE && sprache == "auto") {
                    throw IllegalStateException("Cohere braucht Deutsch oder Polnisch.")
                }
                geladen = modellLaden(this, modell, ort, effektiv)
                val anfang = System.nanoTime()
                val text = geladen.erkenne(proben, abtastrate)
                val dauer = (System.nanoTime() - anfang) / 1_000_000L
                val zeile = Messzeile(
                    modell = modell.id,
                    sprache = effektiv,
                    quelle = "mikro",
                    ladezeitMs = geladen.ladezeitMs,
                    audioMs = audioMillisekunden(proben.size, abtastrate),
                    erkennungszeitMs = dauer,
                    pssKb = pssKilobyte(this),
                    apkBytes = apkBytes(this),
                    modellBytes = ort.bytes,
                    wer = null,
                    erwartet = "",
                    erkannt = text,
                )
                Messung.anhaengen(this, zeile)
                ui {
                    textErkannt.text = text
                    textErwartet.text = ""
                    textMessung.text = zeile.text() + "\n" + Messung.csvDatei(this).absolutePath
                    zeigeStatus("Fertig.")
                }
            } catch (ex: Exception) {
                Log.e(TAG, "Mikrofon-Erkennung fehlgeschlagen", ex)
                ui { zeigeStatus(ex.message ?: "Erkennung fehlgeschlagen") }
            } finally {
                geladen?.schliessen()
                ui { setzeBeschaeftigt(false) }
            }
        }
    }

    private fun starteWavTest(modellId: String, sprache: String, extraPfad: String?) {
        if (beschaeftigt || aufnahmeAktiv) {
            zeigeStatus("Es läuft schon eine Erkennung.")
            return
        }
        val modell = Katalog.nachId(modellId)
        if (modell == null) {
            zeigeStatus("Unbekanntes Modell: $modellId")
            return
        }
        setzeBeschaeftigt(true)
        zeigeStatus("WAV-Test ${modell.anzeige} …")
        ausfuehrung.execute {
            val bericht = StringBuilder()
            var geladen: GeladenesModell? = null
            try {
                val clips = ladeTestclips(this).filter { clip ->
                    sprache == "auto" || clip.sprache == sprache
                }
                if (clips.isEmpty()) throw IllegalStateException("Keine Test-WAVs für $sprache")
                val ort = sucheModell(this, modell, extraPfad)
                val ersteSprache = spracheFuerLauf(modell, sprache, clips.first().sprache)
                geladen = modellLaden(this, modell, ort, ersteSprache)
                bericht.append("STATUS ok\n")
                bericht.append("modell ").append(modell.id).append('\n')
                bericht.append("sprache ").append(sprache).append('\n')
                bericht.append("ladezeit_ms ").append(geladen.ladezeitMs).append('\n')
                bericht.append("ort ").append(ort.wurzel).append('\n')
                if (modell.art == ModellArt.COHERE && sprache == "auto") {
                    bericht.append("hinweis Cohere ohne Automatik, Sprache kommt aus der WAV-Datei\n")
                }
                var werSumme = 0.0
                val zeilen = StringBuilder()
                clips.forEachIndexed { index, clip ->
                    val effektiv = spracheFuerLauf(modell, sprache, clip.sprache)
                    geladen?.spracheSetzen(effektiv)
                    val welle = leseTestwelle(this, clip.datei)
                    val anfang = System.nanoTime()
                    val text = geladen?.erkenne(welle.proben, welle.abtastrate).orEmpty()
                    val dauer = (System.nanoTime() - anfang) / 1_000_000L
                    val wer = Wortfehler.rate(clip.text, text)
                    werSumme += wer
                    val messung = Messzeile(
                        modell = modell.id,
                        sprache = effektiv,
                        quelle = "wav:${clip.datei}",
                        ladezeitMs = if (index == 0) geladen?.ladezeitMs ?: 0L else 0L,
                        audioMs = audioMillisekunden(welle.proben.size, welle.abtastrate),
                        erkennungszeitMs = dauer,
                        pssKb = pssKilobyte(this),
                        apkBytes = apkBytes(this),
                        modellBytes = ort.bytes,
                        wer = wer,
                        erwartet = clip.text,
                        erkannt = text,
                    )
                    Messung.anhaengen(this, messung)
                    zeilen.append(clip.datei)
                        .append(" wer=").append(String.format(Locale.US, "%.3f", wer))
                        .append(" erkannt=").append(text)
                        .append('\n')
                    ui {
                        textErkannt.text = text
                        textErwartet.text = clip.text + "\nWER " +
                            String.format(Locale.US, "%.3f", wer)
                        textMessung.text = messung.text()
                        zeigeStatus("WAV ${index + 1}/${clips.size}")
                    }
                }
                val mittel = werSumme / clips.size
                bericht.append("dateien ").append(clips.size).append('\n')
                bericht.append("mittel_wer ").append(String.format(Locale.US, "%.4f", mittel)).append('\n')
                bericht.append("csv ").append(Messung.csvDatei(this).absolutePath).append('\n')
                bericht.append("---\n")
                bericht.append(zeilen)
                Messung.schreibeLauf(this, bericht.toString())
                Log.i(TAG, "WAVTEST_FERTIG status=ok datei=${Messung.laufDatei(this).absolutePath}")
                ui {
                    textErwartet.text = "Mittel-WER ${String.format(Locale.US, "%.3f", mittel)}\n" +
                        Messung.laufDatei(this).absolutePath
                    zeigeStatus("WAV-Test fertig.")
                }
            } catch (ex: Exception) {
                Log.e(TAG, "WAV-Test fehlgeschlagen", ex)
                val text = "STATUS fehler\n${ex.message}\n"
                Messung.schreibeLauf(this, text)
                Log.i(TAG, "WAVTEST_FERTIG status=fehler datei=${Messung.laufDatei(this).absolutePath}")
                ui { zeigeStatus(ex.message ?: "WAV-Test fehlgeschlagen") }
            } finally {
                geladen?.schliessen()
                ui { setzeBeschaeftigt(false) }
            }
        }
    }

    private fun setzeBeschaeftigt(wert: Boolean) {
        beschaeftigt = wert
        buttonWav.isEnabled = !wert
        buttonAufnahme.isEnabled = !wert || aufnahmeAktiv
        buttonHalten.isEnabled = !wert
        spinnerModell.isEnabled = !wert
        spinnerSprache.isEnabled = !wert
    }

    private fun zeigeStatus(text: String) {
        textStatus.text = text
    }

    private fun ui(block: () -> Unit) {
        if (isDestroyed) return
        runOnUiThread {
            if (!isDestroyed) block()
        }
    }

    companion object {
        private const val TAG = "Spracherkennung"
    }
}
