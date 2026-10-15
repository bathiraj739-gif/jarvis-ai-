package com.jarvis.ai

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.Send
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import androidx.lifecycle.ViewModel
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.POST
import java.util.Locale


data class ChatMessage(val text: String, val isUser: Boolean)


data class ChatRequest(val text: String, val user_id: String = "android_user")


data class ChatResponse(
    val status: String,
    val response: String,
    val intent: String? = null,
    val confidence: Double? = null,
    val error: String? = null,
)


interface JarvisApiService {
    @POST("api/v1/chat")
    suspend fun sendMessage(@Body request: ChatRequest): ChatResponse
}


object RetrofitClient {
    // Emulator: 10.0.2.2
    // Real phone on same Wi-Fi: replace with your PC LAN IP, e.g. http://192.168.1.10:8000/
    private const val BASE_URL = "http://10.0.2.2:8000/"

    val instance: JarvisApiService by lazy {
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(JarvisApiService::class.java)
    }
}


class ChatViewModel : ViewModel() {
    private val _messages = MutableStateFlow(
        listOf(ChatMessage("JARVIS online. Ask me anything.", isUser = false))
    )
    val messages = _messages.asStateFlow()

    private val _isListening = MutableStateFlow(false)
    val isListening = _isListening.asStateFlow()

    fun setListening(listening: Boolean) {
        _isListening.value = listening
    }

    suspend fun sendToJarvis(text: String) {
        val trimmed = text.trim()
        if (trimmed.isEmpty()) return

        _messages.value = _messages.value + ChatMessage(trimmed, isUser = true)

        try {
            val result = RetrofitClient.instance.sendMessage(ChatRequest(trimmed))
            val reply = result.response.ifBlank {
                result.error ?: "JARVIS returned an empty response."
            }
            _messages.value = _messages.value + ChatMessage(reply, isUser = false)
        } catch (exc: Exception) {
            _messages.value = _messages.value + ChatMessage(
                "Unable to connect to the JARVIS backend. Check the backend URL and that the server is running.",
                isUser = false,
            )
        }
    }
}


@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun JarvisApp(
    viewModel: ChatViewModel = viewModel(),
    onMicClick: () -> Unit,
) {
    val messages by viewModel.messages.collectAsState()
    val isListening by viewModel.isListening.collectAsState()
    var inputText by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()

    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Color(0xFF67E8F9),
            secondary = Color(0xFF22D3EE),
            background = Color(0xFF020617),
            surface = Color(0xFF0F172A),
        )
    ) {
        Scaffold(
            topBar = {
                CenterAlignedTopAppBar(
                    title = {
                        Text(
                            text = "JARVIS Mobile",
                            fontWeight = FontWeight.Bold,
                            color = Color(0xFF67E8F9),
                        )
                    },
                    colors = TopAppBarDefaults.centerAlignedTopAppBarColors(
                        containerColor = Color(0xFF020617),
                    ),
                )
            },
            containerColor = Color(0xFF020617),
        ) { padding ->
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .padding(16.dp),
            ) {
                LazyColumn(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    items(messages) { message ->
                        ChatBubble(message = message)
                    }
                }

                Spacer(modifier = Modifier.height(16.dp))

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    OutlinedTextField(
                        value = inputText,
                        onValueChange = { inputText = it },
                        modifier = Modifier.weight(1f),
                        placeholder = {
                            Text("Type a command or question")
                        },
                        shape = RoundedCornerShape(18.dp),
                        singleLine = false,
                        maxLines = 3,
                    )

                    Spacer(modifier = Modifier.width(8.dp))

                    FloatingActionButton(
                        onClick = {
                            val message = inputText.trim()
                            if (message.isNotEmpty()) {
                                inputText = ""
                                scope.launch {
                                    viewModel.sendToJarvis(message)
                                }
                            }
                        },
                        containerColor = Color(0xFF67E8F9),
                        shape = CircleShape,
                    ) {
                        androidx.compose.material3.Icon(
                            imageVector = Icons.Default.Send,
                            contentDescription = "Send",
                            tint = Color.Black,
                        )
                    }

                    Spacer(modifier = Modifier.width(8.dp))

                    FloatingActionButton(
                        onClick = onMicClick,
                        containerColor = if (isListening) Color(0xFFEF4444) else Color(0xFF22D3EE),
                        shape = CircleShape,
                    ) {
                        androidx.compose.material3.Icon(
                            imageVector = Icons.Default.Mic,
                            contentDescription = "Speak",
                            tint = Color.Black,
                        )
                    }
                }

                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = if (isListening) "Listening..." else "Ready",
                    color = Color(0xFF94A3B8),
                    fontSize = 13.sp,
                )
            }
        }
    }
}


@Composable
private fun ChatBubble(message: ChatMessage) {
    Box(
        modifier = Modifier.fillMaxWidth(),
        contentAlignment = if (message.isUser) Alignment.CenterEnd else Alignment.CenterStart,
    ) {
        Surface(
            color = if (message.isUser) Color(0xFF0EA5E9) else Color(0xFF1E293B),
            shape = RoundedCornerShape(16.dp),
        ) {
            Text(
                text = message.text,
                modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                color = Color.White,
                fontSize = 15.sp,
            )
        }
    }
}


class MainActivity : ComponentActivity() {
    private lateinit var speechRecognizer: SpeechRecognizer

    private val requestPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (!isGranted) {
            Toast.makeText(this, "Microphone permission is required", Toast.LENGTH_SHORT).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        checkPermission()
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)

        setContent {
            val viewModel: ChatViewModel = viewModel()
            JarvisApp(
                viewModel = viewModel,
                onMicClick = { startListening(viewModel) },
            )
        }
    }

    private fun checkPermission() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
        }
    }

    private fun startListening(viewModel: ChatViewModel) {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Toast.makeText(this, "Speech recognition is not available", Toast.LENGTH_SHORT).show()
            return
        }

        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM,
            )
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
            putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
        }

        speechRecognizer.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {
                viewModel.setListening(true)
            }

            override fun onBeginningOfSpeech() = Unit

            override fun onRmsChanged(rmsdB: Float) = Unit

            override fun onBufferReceived(buffer: ByteArray?) = Unit

            override fun onEndOfSpeech() {
                viewModel.setListening(false)
            }

            override fun onError(error: Int) {
                viewModel.setListening(false)
            }

            override fun onResults(results: Bundle?) {
                viewModel.setListening(false)
                val text = results
                    ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    ?.firstOrNull()
                    ?.trim()

                if (!text.isNullOrEmpty()) {
                    lifecycleScope.launch {
                        viewModel.sendToJarvis(text)
                    }
                }
            }

            override fun onPartialResults(partialResults: Bundle?) = Unit

            override fun onEvent(eventType: Int, params: Bundle?) = Unit
        })

        speechRecognizer.startListening(intent)
    }

    override fun onDestroy() {
        if (::speechRecognizer.isInitialized) {
            speechRecognizer.destroy()
        }
        super.onDestroy()
    }
}
