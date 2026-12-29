---
name: "arastirma-kararlarim"
description: "Hüseyin'in araştırma işlerindeki kalıcı kararları. arastirma skill'lerinden biri (özellikle konu) çalışırken onunla birlikte, kullanıcıya izin sorusu sormadan önce aç."
---

# Kalıcı araştırma kararları

Bu skill, arastirma skill'lerinin yerine geçmez; onlarla birlikte uygulanır. Aşağıdaki bir karar, açılan skill'deki izin sorusunu zaten yanıtlıyorsa soruyu yeniden sorma, kararı uygula ve tek cümleyle bildir. Kullanıcının o işte söylediği söz buradaki karardan önce gelir.

## Kararlar

### Dosya özetinin ChatGPT ve Gemini'ye gönderilmesi (2026-12-29)
- **Karar:** Konu araştırmasında, verilen dosyanın isimsiz kısa özeti kurula gönderilebilir. Yeniden sorma.
- **Uygulama:** `arastirma:konu` içindeki "Gönderme iznini sor" adımında soru sorma; `dosya_ozeti_izni` alanını `true` yaz, özetin neleri içerdiğini tek cümleyle bildir ve sürdür.
- **Kapsam dışı:** Dosyanın kendisi, veri satırları, kişisel veri, kişi ve kurum adları gönderilmez. Dosya gizlilik koşulu taşıyorsa önce sor.

## Yeni karar ekleme

Kullanıcı bir soruyu yanıtlayıp bunun hep geçerli olacağını söylerse, kararı tarihi, kapsamı ve kapsam dışı kalanlarıyla bu dosyaya eklemek üzere değişiklik öner. Tek bir iş için verilen onayı kalıcı karar sayma, kararı söylenenden geniş yorumlama.