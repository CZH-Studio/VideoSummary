export interface Summary {
  summary: string
  key_points: number[]
  key_words: string[]
}
export type ASR = [number, number, string]
export type ASRList = ASR[]
export interface ASRResult {
  language: string
  probablity: number
  result: ASRList
}
export type Music = [number, string, string, string, string]
export type MusicList = Music[]
export interface VLMResult {
  description: string
}
export interface Info {
  code: number
  data: {
    video: boolean
    audio: boolean
    cover: string | null
    summary: Summary | null
    asr: ASRResult | null
    mr: MusicList | null
    vlm: VLMResult | null
  }
}
export interface Video {
  name: string
  cover: string
}
export type VideoList = Video[]
export interface LSResult {
  code: number
  data: VideoList
}
export interface HttpResponse {
  code: number
  data: boolean | string
}
export interface WSResponse {
  code: number
  data: {
    done: boolean
    result: string
  }
}