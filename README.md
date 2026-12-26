# Glaze • a reading desk for ceramics labels

[Open the gallery](https://glaze-7ac00fb902.azurewebsites.net) · [Collection](https://glaze-7ac00fb902.azurewebsites.net/collection) · [Video and subtitles](https://github.com/vvaishnavi1945/comm034-glaze/releases/tag/v1.0)

Two museum labels have 23 words each and exactly the same sentence lengths. One opens three sentences with “A”. Which one would you edit? Choose **Try the ceramics set** and **Compare labels**, then switch from the jug to the tile. The third object, a green bowl, shows how a short average can hide a long sentence.

The public demonstration accepts invented, non-sensitive material only. File names, hashes, timestamps, sizes, ranked vocabulary and summary counts can persist. Anyone can publish aggregate results or see the collection. Do not upload confidential or personal documents. The app does not archive the submitted documents. A short label can still be recognisable from its words.

## Local gallery

Use Python 3.12. In a fresh virtual environment, run these commands from the project root.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python gallery.py
```

Visit http://127.0.0.1:5091. State lasts for this process. To try scheduled updates locally set GLAZE_SECONDS to 30 before starting the process. Otherwise it waits eight hours. Open **Collection**, publish once, then add another file. Refresh after the next timer tick and compare event counts.

### HTTP examples

```sh
curl -F labels=@labels/01-Jug.txt -F labels=@labels/02-Tile.txt -F show=openings -F show=lengths http://127.0.0.1:5091/review
curl -X POST -H "X-Gallery: editor" http://127.0.0.1:5091/edition
curl http://127.0.0.1:5091/summary
```

- Choose one to six UTF-8 .txt files up to 512 KiB each. Repeat show for any subset of words, openings and lengths. A 400 response indicates a bad selection or file count. A 422 means all items failed. Mixed results retain input order. Individual profiles must compress to 60,000 bytes or fewer.
- reading.py implements three filename functions plus a shared scan. The exclusions in exclusions.txt come from Andrew Crossan’s COMM034 Coursework 2026, Figure 1. Apostrophes and internal hyphens stay in words. Tied counts sort by term. Lengths use population deviation. The rules for abbreviations are deliberately narrow.
- gallery.py uses one four-thread pool per Python process. A reader hashes bytes before interpreting them. catalogue.py performs an Azure Table point read, obtains a short exclusive blob lease on a miss, checks again and inserts a complete analysis. Any subset is then cheap to return. Byte changes matter, even if the displayed text looks identical.
- editions.py moves up to 48 unseen profiles per event into an SQLite database persisted in a private blob. Manual and timer paths share a publication lease. Each publication rescans keys and replaces the complete database file. The read path downloads a snapshot and runs view.sql without querying the live cache. Only retained top terms contribute to collection rankings. The last 100 events are kept and 12 displayed.

### Repeat a measurement

```sh
python measure.py http://127.0.0.1:5091 results FreshTag01
```

Choose a new alphanumeric tag for each trial. This sends synthetic text, adds records and overwrites measurement files in the output directory. The script compares an initial upload with five renamed copies, and three rounds of four independent uploads with one four-file request. It rotates the order and checks response content. Results include the network and client. Use the local version for repeated trials.

## Azure deployment

Use an isolated working copy, an Azure CLI session for the intended subscription, Python on PATH as python and Terraform 1.9 or later in the 1.x series. The deployment requires Microsoft.Web, Microsoft.Storage and Microsoft.ManagedIdentity to be registered, a region with Flex Consumption capacity, permission to create a resource group and storage resources, and permission to assign roles. This creates billable resources. Use a new, dedicated group. Keep local state, backups, plans and credentials private.

```sh
az account show --query "{subscription:name, id:id}"
cd infra
export TF_VAR_subscription="$(az account show --query id -o tsv)"
export TF_VAR_tenant="$(az account show --query tenantId -o tsv)"
export TF_VAR_location=spaincentral
export TF_VAR_group=rg-glaze-study
terraform init
terraform workspace new gallery
terraform validate
terraform plan -out=reviewed
terraform apply reviewed
terraform output -raw url
```

The commands use a POSIX shell. Reuse the original workspace and local state for later changes. The root provisions a Python Flex app, plan, host role and content-checked ZIP release. The catalogue module creates the identity, account, private containers, table and application roles. The HTTP and timer bindings live in function_app.py. The first publication materialises the schema. Remote build installs requirements. release.py checks the active scope and the package hash, removes empty credential placeholders and verifies the live version and summary. If a fresh role takes time to propagate, inspect the failure, then review another plan in the same workspace.

The interval defaults to **00:00, 08:00 and 16:00 UTC**. A short test can override TF_VAR_interval with `0 */2 * * * *`. Unset the override and apply a fresh plan immediately afterwards. Confirm GLAZE_INTERVAL equals `0 0 */8 * * *`. For final removal review `terraform plan -destroy` and run `terraform destroy` only from the same verified workspace and subscription. This also removes stored results.

## Limits

This demonstration uses Azure and a small relational snapshot. It does not implement the Google Cloud services or billing report required by the coursework. The editor header indicates intent and provides no user authentication. Before accepting real collections, add access control and rate limits, separate host and application data, introduce a retention policy and version the cache when analysis rules change. Work lasting longer than a lease needs renewal. A worker crash before insertion can require a retry. No production throughput guarantee is implied.

Generative AI assisted with implementation, tests, documentation, illustration and the narrated demonstration. All three sample texts are illustrative.
