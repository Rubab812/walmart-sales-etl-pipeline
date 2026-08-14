from __future__ import annotations
from pathlib import Path
from google.cloud import storage
from gcp_config import GCPConfig

def get_storage_client(config: GCPConfig)->storage.Client:
    return storage.Client(project= config.project_id)


def verify_bucket(config: GCPConfig) -> None:
    client = get_storage_client(config)
    bucket= client.bucket(config.bucket_name)

    if not bucket.exists(client=client):
        raise FileNotFoundError(
            f"Bucket does not exist or is not accessible: "
            f"gs://{config.bucket_name}"
        )


def upload_csv_files(
        config: GCPConfig,
        local_directory: Path,
        destination_prefix: str = "raw/walmart",
) -> list[str]:
    client= get_storage_client(config)
    bucket= client.bucket(config.bucket_name)
    files = sorted(local_directory.glob("*.csv"))

    if not files:
        raise FileNotFoundError(
            f"No CSV files found in {local_directory}"
        )

    uploaded_objects: list[str] = []

    for file_path in files:
        object_name = (
            f"{destination_prefix.rstrip('/')}/{file_path.name}"
        )
        blob = bucket.blob(object_name)

        if blob.exists(client=client):
            print(f"Object already exists; keeping it : gs://{config.bucket_name}/{object_name}")
        else:
            blob.upload_from_filename(
                file_path,
                content_type="text/csv",
            )

            print(f"Uploaded: gs://{config.bucket_name}/{object_name}")

        uploaded_objects.append(object_name)

    return uploaded_objects 

def list_obejects(
    config: GCPConfig,
    prefix: str,
)-> list[str]:

    client = get_storage_client(config)
    return [
        blob.name
        for blob in client.list_blobs(
            config.bucket_name,
            prefix=prefix,
        )
    ]

def download_object(
        config: GCPConfig,
        object_name: str,
        destination: Path,
) -> Path:
    client = get_storage_client(config)
    bucket = client.bucket(config.bucket_name)
    blob = bucket.blob(object_name)

    if not blob.exists(client=client):
        raise FileNotFoundError(
            f"Object not found: gs://{config.bucket_name}/{object_name}"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    blob.download_to_filename(destination)
    return destination

def archive_object(
        config: GCPConfig,
        source_object: str,
        archive_prefix: str = "archive/walmart",
)-> str:

    client = get_storage_client(config)
    bucket = client.bucket(config.bucket_name)
    source_blob = bucket.blob(source_object)

    if not source_blob.exists(client=client):
        raise FileNotFoundError(
            "Source object not found: gs://{config.bucket_name}/{source_object}"
        )

    file_name = source_object.rsplit("/", maxsplit=1)[-1]
    archive_object_name = f"{archive_prefix.rstrip('/')}/{file_name}"

    bucket.copy_blob(
        source_blob,
        bucket,
        new_name=archive_object_name,
    )

    source_blob.delete()
    return archive_object_name
