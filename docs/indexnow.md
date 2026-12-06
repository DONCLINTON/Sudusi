# Sudusi IndexNow operations

## New articles
The publisher submits newly published, fully synced articles automatically through
`/.netlify/functions/indexnow-submit`.

## Article updates and deletions
The same endpoint accepts an event label of `updated` or `deleted`:

```sh
curl -i -X POST https://sudusi.netlify.app/.netlify/functions/indexnow-submit \
  -H "Content-Type: application/json" \
  -d '{"url":"https://sudusi.netlify.app/article/ARTICLE-SLUG","event":"updated"}'
```

For a deletion, use `"event":"deleted"`. IndexNow receives the article URL in either case;
the event label is for Sudusi logs and response clarity. IndexNow itself is notified that
the URL changed; it does not receive a separate deletion command.

**Current UI limitation:** the repository currently has no article edit or delete
workflow, so there are no existing actions to attach these notifications to yet.
When those controls are added, call this endpoint after the Supabase update/delete
succeeds. For a deleted article, submit its former canonical URL.

## Bulk submission
Open the repository's **Actions** tab, select **IndexNow Bulk Submit**, choose
**Run workflow**, and confirm. The workflow reads all rows where
`source=sudusi` and `status=published` from Supabase, uses each row's slug
(or ID as the existing renderer fallback), deduplicates canonical URLs, and submits
them in batches of at most 10,000 URLs. The Supabase anon key and IndexNow key are
public protocol/client keys, not privileged database credentials.

A successful workflow run means IndexNow accepted the submitted batches; it does
not guarantee that a search engine will crawl or index every article.
