package com.archivist.app.ui.librarian

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.archivist.app.data.remote.CitationDto
import com.archivist.app.data.repository.ItemRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ChatTurn(val question: String, val answer: String, val citations: List<CitationDto>)

@HiltViewModel
class LibrarianViewModel @Inject constructor(
    private val repository: ItemRepository,
) : ViewModel() {

    private val _turns = MutableStateFlow<List<ChatTurn>>(emptyList())
    val turns: StateFlow<List<ChatTurn>> = _turns.asStateFlow()

    private var conversationId: String? = null

    fun ask(message: String) {
        viewModelScope.launch {
            runCatching { repository.askLibrarian(message, conversationId) }
                .onSuccess { response ->
                    conversationId = response.conversation_id
                    _turns.value = _turns.value + ChatTurn(message, response.answer, response.citations)
                }
                .onFailure { error ->
                    _turns.value = _turns.value + ChatTurn(
                        message,
                        "Couldn't reach the librarian: ${error.message}",
                        emptyList(),
                    )
                }
        }
    }
}

@Composable
fun LibrarianChatScreen(viewModel: LibrarianViewModel = hiltViewModel()) {
    val turns by viewModel.turns.collectAsState()
    var input by remember { mutableStateOf("") }

    Scaffold(topBar = { TopAppBar(title = { Text("AI Librarian") }) }) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(16.dp)) {
            LazyColumn(Modifier.fillMaxSize().weight(1f)) {
                items(turns) { turn ->
                    Column(Modifier.padding(vertical = 8.dp)) {
                        Text("You: ${turn.question}")
                        Text("Librarian: ${turn.answer}")
                        turn.citations.forEach { citation ->
                            Text("↳ source item ${citation.item_id}: ${citation.snippet}")
                        }
                    }
                }
            }
            Row(Modifier.fillMaxWidth()) {
                OutlinedTextField(
                    value = input,
                    onValueChange = { input = it },
                    label = { Text("Ask about your archive…") },
                    modifier = Modifier.weight(1f),
                )
                Button(onClick = {
                    if (input.isNotBlank()) {
                        viewModel.ask(input)
                        input = ""
                    }
                }) { Text("Ask") }
            }
        }
    }
}
