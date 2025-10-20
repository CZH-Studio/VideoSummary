# API Documentation
## /ls
request: GET  
response:
```json
{
    "code": 200,
    "data": [
        {"name": "video_filename", "cover": "base64_encoded_image_data"},
        ...
    ]
}
```
## /delete
request: GET
```json
{
    "name": "video_filename"
}
```
response: successful
```json
{
    "code": 200,
    "data": true
}
```
response: failed
```json
{
    "code": -1,
    "data": "视频xx不存在"
}
```
## /info
request: GET
```json
{
    "name": "video_filename"
}
```
response: successful
```json
{
    "code": 200,
    "data": {
        "video": true,
        "audio": true / false,
        "cover": "base64" / null,
        "asr": {
            "language": "zh",
            "probablity": 0.99,
            "result": [
                [0.0, 1.0, "句子1"],
                ...
            ]
        } / null,
        "summary": {
            "summary": "",
            "key_points": [
                1.0,
                10.0,
                ...
            ],
            "key_words": [
                "关键词1",
                ...
            ]
        } / null,
        "mr": [
            [id, name, artists, ablum, time],
            ...
        ] / null,
        "vlm": {
            "description": "视频描述"
        } / null
    }
}
```
## upload
request: websocket

## run
request: websocket
