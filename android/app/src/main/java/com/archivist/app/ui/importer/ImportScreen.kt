package com.archivist.app.ui.importer

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.spacedBy
import androidx.compose.material3.Button
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import com.archivist.app.capture.GpsExifExtractor
import com.archivist.app.capture.SmsCallLogImporter
import com.archivist.app.data.repository.ItemRepository
import com.archivist.app.sync.SyncScheduler
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.launch
import java.io.File
import javax.inject.Inject

@HiltViewModel
class ImportViewModel @Inject constructor(
    val repository: ItemRepository,
) : ViewModel()

@Composable
fun ImportScreen(viewModel: ImportViewModel = hiltViewModel()) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var statusMessage by remember { mutableStateOf("") }

    val documentPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        scope.launch {
            val mimeType = context.contentResolver.getType(uri) ?: "application/octet-stream"
            val kind = if (mimeType.startsWith("image/")) "photo" else "document"
            val exif = if (mimeType.startsWith("image/")) GpsExifExtractor.extract(context, uri) else null

            val localFile = File.createTempFile("archivist_import_", null, context.cacheDir)
            context.contentResolver.openInputStream(uri)?.use { input ->
                localFile.outputStream().use { output -> input.copyTo(output) }
            }

            viewModel.repository.enqueueForUpload(
                localFilePath = localFile.absolutePath,
                kind = kind,
                source = "manual_import",
                gpsLat = exif?.lat,
                gpsLon = exif?.lon,
                capturedAtEpochMs = exif?.capturedAtEpochMs,
            )
            SyncScheduler.scheduleUploadSync(context)
            statusMessage = "Queued for upload."
        }
    }

    val smsPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        scope.launch {
            statusMessage = "Importing SMS export…"
            val part = SmsCallLogImporter.uriToMultipart(context, uri, "file", "text/xml")
            runCatching { viewModel.repository.importSmsExport(part) }
                .onSuccess { statusMessage = "Imported ${it.size} SMS thread(s)." }
                .onFailure { statusMessage = "SMS import failed: ${it.message}" }
        }
    }

    val callLogPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        scope.launch {
            statusMessage = "Importing call log…"
            val part = SmsCallLogImporter.uriToMultipart(context, uri, "file", "text/csv")
            runCatching { viewModel.repository.importCallLogExport(part) }
                .onSuccess { statusMessage = "Imported ${it.size} call record(s)." }
                .onFailure { statusMessage = "Call log import failed: ${it.message}" }
        }
    }

    Scaffold(topBar = { TopAppBar(title = { Text("Import") }) }) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(16.dp),
            verticalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(12.dp),
        ) {
            Text(
                "SMS and call logs are never captured live — export them from your " +
                    "phone's own backup tool (e.g. SMS Backup & Restore) and import the file here."
            )
            Button(onClick = { documentPicker.launch("*/*") }) { Text("Import document or photo") }
            Button(onClick = { smsPicker.launch("text/xml") }) { Text("Import SMS export (XML)") }
            Button(onClick = { callLogPicker.launch("text/csv") }) { Text("Import call log (CSV)") }
            Text("Gmail import and Google Drive backup mirror are not implemented in this scaffold yet.")
            if (statusMessage.isNotBlank()) Text(statusMessage)
        }
    }
}
