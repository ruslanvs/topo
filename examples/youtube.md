# Video Platform Architecture

A YouTube-like system with upload ingestion, metadata pipeline, and content delivery.

## Grafo Source

```json
{
  "version": "0.3",
  "id": "video-platform",
  "title": "Video Platform Architecture",
  "description": "YouTube-like system with upload ingestion, metadata pipeline, and content delivery",
  "direction": "TD",
  "nodes": {
    "clients": {
      "title": "Clients",
      "type": "group",
      "nodes": {
        "creator": { "title": "Creator", "type": "person" },
        "web": { "title": "Web Player", "type": "system" },
        "mobile": { "title": "Mobile App", "type": "system" }
      }
    },
    "ingestion": {
      "title": "Ingestion",
      "type": "group",
      "nodes": {
        "upload-api": { "title": "Upload API", "type": "api" },
        "upload-processor": { "title": "Upload Processor", "type": "worker" },
        "transcode-queue": { "title": "Transcode Queue", "type": "queue" },
        "transcoder": { "title": "Transcoder", "type": "worker" },
        "thumbnailer": { "title": "Thumbnail Generator", "type": "worker" }
      },
      "edges": {
        "processor-queue": { "from": "upload-processor", "to": "transcode-queue", "type": "publish" },
        "transcode-pull": { "from": "transcoder", "to": "transcode-queue", "type": "subscribe" },
        "thumbnail-pull": { "from": "thumbnailer", "to": "transcode-queue", "type": "subscribe" }
      }
    },
    "metadata": {
      "title": "Metadata",
      "type": "group",
      "nodes": {
        "catalog": { "title": "Video Catalog", "type": "service" },
        "search": { "title": "Search Service", "type": "service" },
        "recs": { "title": "Recommendations", "type": "service" },
        "video-db": { "title": "Video DB", "type": "database" },
        "search-index": { "title": "Search Index", "type": "database" }
      },
      "edges": {
        "catalog-db": { "from": "catalog", "to": "video-db", "type": "query" },
        "catalog-index": { "from": "catalog", "to": "search-index", "label": "index update", "type": "async" },
        "search-query": { "from": "search", "to": "search-index", "type": "query" },
        "recs-db": { "from": "recs", "to": "video-db", "type": "query" }
      }
    },
    "delivery": {
      "title": "Delivery",
      "type": "group",
      "nodes": {
        "streaming": { "title": "Streaming API", "type": "api" },
        "cdn": { "title": "CDN", "type": "cache" }
      },
      "edges": {
        "cdn-miss": { "from": "cdn", "to": "streaming", "label": "cache miss", "type": "request" }
      }
    },
    "storage": {
      "title": "Blob Storage",
      "type": "group",
      "nodes": {
        "raw": { "title": "Raw Videos", "type": "storage" },
        "encoded": { "title": "Encoded Videos", "type": "storage" },
        "thumbnails": { "title": "Thumbnails", "type": "storage" }
      }
    }
  },
  "edges": {
    "creator-api": { "from": "clients.creator", "to": "ingestion.upload-api", "label": "request upload URL", "type": "request" },
    "api-presign": { "from": "ingestion.upload-api", "to": "storage.raw", "label": "generate pre-signed URL", "type": "request" },
    "creator-upload": { "from": "clients.creator", "to": "storage.raw", "label": "multipart upload", "type": "flow" },
    "raw-event": { "from": "storage.raw", "to": "ingestion.upload-processor", "label": "upload complete", "type": "event" },
    "processor-catalog": { "from": "ingestion.upload-processor", "to": "metadata.catalog", "label": "register metadata", "type": "request" },
    "transcoder-read": { "from": "ingestion.transcoder", "to": "storage.raw", "type": "query" },
    "transcoder-write": { "from": "ingestion.transcoder", "to": "storage.encoded", "type": "flow" },
    "thumbnailer-read": { "from": "ingestion.thumbnailer", "to": "storage.raw", "type": "query" },
    "thumbnailer-write": { "from": "ingestion.thumbnailer", "to": "storage.thumbnails", "type": "flow" },
    "web-cdn": { "from": "clients.web", "to": "delivery.cdn", "type": "request" },
    "mobile-cdn": { "from": "clients.mobile", "to": "delivery.cdn", "type": "request" },
    "streaming-encoded": { "from": "delivery.streaming", "to": "storage.encoded", "type": "query" },
    "web-search": { "from": "clients.web", "to": "metadata.search", "type": "request" },
    "mobile-recs": { "from": "clients.mobile", "to": "metadata.recs", "type": "request" }
  }
}
```

## Rendered (Mermaid)

```mermaid
flowchart TD
    subgraph clients[Clients]
        clients_creator([Creator])
        clients_web[Web Player]
        clients_mobile[Mobile App]
    end
    subgraph ingestion[Ingestion]
        ingestion_upload_api[Upload API]
        ingestion_upload_processor(Upload Processor)
        ingestion_transcode_queue{{Transcode Queue}}
        ingestion_transcoder(Transcoder)
        ingestion_thumbnailer(Thumbnail Generator)
        ingestion_upload_processor -..-> ingestion_transcode_queue
        ingestion_transcoder -.-> ingestion_transcode_queue
        ingestion_thumbnailer -.-> ingestion_transcode_queue
    end
    subgraph metadata[Metadata]
        metadata_catalog[Video Catalog]
        metadata_search[Search Service]
        metadata_recs[Recommendations]
        metadata_video_db[(Video DB)]
        metadata_search_index[(Search Index)]
        metadata_catalog --> metadata_video_db
        metadata_catalog -..->|index update| metadata_search_index
        metadata_search --> metadata_search_index
        metadata_recs --> metadata_video_db
    end
    subgraph delivery[Delivery]
        delivery_streaming[Streaming API]
        delivery_cdn[(CDN)]
        delivery_cdn -->|cache miss| delivery_streaming
    end
    subgraph storage[Blob Storage]
        storage_raw[(Raw Videos)]
        storage_encoded[(Encoded Videos)]
        storage_thumbnails[(Thumbnails)]
    end
    clients_creator -->|request upload URL| ingestion_upload_api
    ingestion_upload_api -->|generate pre-signed URL| storage_raw
    clients_creator -->|multipart upload| storage_raw
    storage_raw -..->|upload complete| ingestion_upload_processor
    ingestion_upload_processor -->|register metadata| metadata_catalog
    ingestion_transcoder --> storage_raw
    ingestion_transcoder --> storage_encoded
    ingestion_thumbnailer --> storage_raw
    ingestion_thumbnailer --> storage_thumbnails
    clients_web --> delivery_cdn
    clients_mobile --> delivery_cdn
    delivery_streaming --> storage_encoded
    clients_web --> metadata_search
    clients_mobile --> metadata_recs
```

## Key Flows

**Upload flow:** Creator requests a pre-signed upload URL from the Upload API. The API generates the URL against Raw Videos. Creator uploads the file directly via multipart upload. Blob storage emits an upload-complete event to the Upload Processor, which registers metadata in the Video Catalog and publishes a transcode job to the queue.

**Processing flow:** Transcoder and Thumbnail Generator subscribe to the Transcode Queue. Each reads raw video from Raw Videos and writes output to Encoded Videos / Thumbnails respectively.

**Watch flow:** Player → CDN → (cache miss) → Streaming API → Encoded Videos.

**Discovery flow:** Web Player → Search Service → Search Index. Mobile App → Recommendations → Video DB.
