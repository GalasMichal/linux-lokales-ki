package de.galas.spracherkennung

import android.view.View
import android.widget.AdapterView

fun AdapterView<*>.einfacheAuswahl(beiAuswahl: () -> Unit) {
    onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
        override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
            beiAuswahl()
        }

        override fun onNothingSelected(parent: AdapterView<*>?) = Unit
    }
}
