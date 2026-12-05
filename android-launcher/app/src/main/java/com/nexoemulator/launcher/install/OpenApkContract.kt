package com.nexoemulator.launcher.install

import android.content.Context
import android.content.Intent
import android.provider.DocumentsContract
import androidx.activity.result.contract.ActivityResultContracts

/** Elegir un archivo empezando en «Descargas del PC» (la carpeta ~/Descargas compartida con Waydroid). */
class OpenApkContract : ActivityResultContracts.OpenDocument() {
    override fun createIntent(context: Context, input: Array<String>): Intent =
        super.createIntent(context, input).putExtra(
            DocumentsContract.EXTRA_INITIAL_URI,
            DocumentsContract.buildDocumentUri("com.android.externalstorage.documents", "primary:$SHARED_FOLDER"),
        )

    companion object {
        const val SHARED_FOLDER = "Descargas del PC"
    }
}
