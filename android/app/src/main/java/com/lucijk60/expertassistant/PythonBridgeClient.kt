package com.lucijk60.expertassistant

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.time.Instant

/**
 * Sends capture metadata only to the Python process on this same device.
 * No pixels, screenshots, broker credentials, or order requests are sent.
 * The returned status is informational; Android's displayed signal remains WAIT.
 */
internal class PythonBridgeClient(
    private val endpoint: String = "http://127.0.0.1:8765/v1/analyze",
) {
    fun analyze(frameWidth: Int, frameHeight: Int): String {
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(endpoint).openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = CONNECT_TIMEOUT_MS
                readTimeout = READ_TIMEOUT_MS
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
                setRequestProperty("Accept", "application/json")
            }
            val requestBody = JSONObject()
                .put("capture_active", true)
                .put("frame_width", frameWidth)
                .put("frame_height", frameHeight)
                .put("captured_at", Instant.now().toString())
                .toString()
            connection.outputStream.use { stream ->
                stream.write(requestBody.toByteArray(Charsets.UTF_8))
            }
            val code = connection.responseCode
            val bodyStream = if (code in 200..299) connection.inputStream else connection.errorStream
            val responseText = bodyStream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (code !in 200..299) {
                return "Local Python bridge rejected the request (HTTP $code); signal remains WAIT."
            }
            val response = JSONObject(responseText)
            val market = response.optJSONObject("market")
            val product = market?.optString("product_id").orEmpty()
            val provider = market?.optString("provider").orEmpty()
            val fresh = market?.optBoolean("fresh", false) ?: false
            val complete = market?.optBoolean("complete", false) ?: false
            val direction = response.optJSONObject("signal")?.optString("direction", "WAIT")
            if (response.optString("status") != "ok") {
                "Local Python bridge has no verified market snapshot; signal remains WAIT."
            } else if (direction != "WAIT") {
                "Unexpected directional response was rejected by Android; signal remains WAIT."
            } else if (product.isBlank() || provider.isBlank()) {
                "Local Python bridge connected, but the market source is not identified; signal remains WAIT."
            } else if (!fresh || !complete) {
                "Python bridge connected to $product ($provider), but market data is stale or incomplete; signal remains WAIT."
            } else {
                "Python bridge connected · $product · Coinbase spot (not an ExpertOption quote) · chart unvalidated · signal WAIT."
            }
        } catch (_: Exception) {
            "Python bridge unavailable at 127.0.0.1:8765; chart unvalidated, signal remains WAIT."
        } finally {
            connection?.disconnect()
        }
    }

    private companion object {
        const val CONNECT_TIMEOUT_MS = 2500
        const val READ_TIMEOUT_MS = 7000
    }
}
