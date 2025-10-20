export class WSClient {
  private ws: WebSocket | null = null
  private url: string
  private onMessageCallback?: (msg: string) => void

  constructor(url: string) {
    this.url = url
  }

  connect(onMessage: (msg: string) => void) {
    this.onMessageCallback = onMessage
    this.ws = new WebSocket(this.url)

    this.ws.onmessage = (event) => this.onMessageCallback?.(event.data)
    this.ws.onopen = () => console.log(`[WS] Connected: ${this.url}`)
    this.ws.onclose = () => console.log(`[WS] Closed: ${this.url}`)
    this.ws.onerror = (err) => console.error(`[WS] Error: ${this.url}`, err)
  }

  send(data: any) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(typeof data === 'string' ? data : JSON.stringify(data))
    }
  }

  close() {
    this.ws?.close()
  }
}
