pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

// Offizielles AAR, nicht ins Git. Prüfsumme aus dem Release v2.0.4.
val sherpaAar = file("app/libs/sherpa-onnx-2.0.4.aar")
val sherpaSha = "1a0408dd0b315e20c2f7a340476c56e5581e923f44e0dc38e9f7750640905efc"
val sherpaUrl = "https://github.com/k2-fsa/sherpa-onnx/releases/download/v2.0.4/sherpa-onnx-2.0.4.aar"

fun sha256Datei(datei: java.io.File): String {
    val md = java.security.MessageDigest.getInstance("SHA-256")
    datei.inputStream().use { input ->
        val puffer = ByteArray(1024 * 1024)
        while (true) {
            val n = input.read(puffer)
            if (n < 0) break
            md.update(puffer, 0, n)
        }
    }
    return md.digest().joinToString("") { "%02x".format(it) }
}

fun sherpaAarSicherstellen() {
    if (sherpaAar.isFile && sha256Datei(sherpaAar) == sherpaSha) {
        return
    }
    sherpaAar.parentFile.mkdirs()
    if (sherpaAar.exists()) sherpaAar.delete()
    println("Lade Sherpa-ONNX-AAR …")
    val verbindung = java.net.URI(sherpaUrl).toURL().openConnection() as java.net.HttpURLConnection
    verbindung.instanceFollowRedirects = true
    verbindung.setRequestProperty("User-Agent", "spracherkennung-android")
    verbindung.connectTimeout = 30_000
    verbindung.readTimeout = 300_000
    verbindung.inputStream.use { input ->
        sherpaAar.outputStream().use { output -> input.copyTo(output) }
    }
    val ist = sha256Datei(sherpaAar)
    check(ist == sherpaSha) { "Sherpa-AAR sha256 stimmt nicht: $ist" }
}

sherpaAarSicherstellen()

rootProject.name = "Spracherkennung"
include(":app")
