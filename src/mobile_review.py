"""Conservative transcript projection for the private mobile RFQ exercise."""
import re

PRODUCT=r'(?:filter (?:15|50)|valve 20|f ?15|f ?50|v ?20)'
Q=r'[1-9][0-9]?'
PAIR=rf'({Q}) units? of ({PRODUCT})'
ONES='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
NUM={word:str(i) for i,word in enumerate(ONES)}
for tens,word in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(),2):
    NUM[word]=str(tens*10)
    for i in range(1,10):
        NUM[word+' '+ONES[i]]=str(tens*10+i)
NUMBER=re.compile(r"\b(?:"+'|'.join(sorted(NUM,key=len,reverse=True))+r")\b")
def norm(text):
    text=text.lower().replace("’","'").strip()
    text=re.sub(r'(?<!\d)[,.!?]|[,.!?](?!\d)',' ',text)
    text=re.sub(r'(?<=[a-z])-(?=[a-z])',' ',text)
    return NUMBER.sub(lambda m:NUM[m[0]],' '.join(text.split()))

def sku(name):
    return name[0].upper()+re.search(r'\d+',name)[0]

def candidate(turns):
    result=project(turns)
    return result if isinstance(result,dict) else None

def project(turns):
    """Return one verified line or a non-submittable mobile status."""
    # Recompute after joining adjacent fragments, so late corrections invalidate a yes.
    product=qty=None
    rejected=False
    multiple=ambiguous=False
    asked=confirmed=offered_more=quantity_prompt=False
    for role,raw in turns:
        s=norm(raw)
        if role=='assistant':
            quantity_prompt=s in ('how many','how many units','how many do you need','how many units do you need','what quantity','what quantity do you need')
            offered_more=confirmed and s in (
                'practice complete nothing submitted anything else to practice',
                'anything else to practice')
            m=re.fullmatch(rf'(?:you want |so |you need )?{PAIR} is that (?:correct|right)',s)
            asked=bool(not (rejected or ambiguous or multiple) and m and (sku(m[2]),int(m[1]))==(product,qty))
            if m or 'is that correct' in s or 'is that right' in s or re.search(r'\d|\b(?:filter|valve|units?|cancelled|canceled)\b',s):
                confirmed=offered_more=False
            continue
        if role!='user': return None
        if re.search(r"\b(?:cancel|stop|never mind|nevermind|forget it|scratch that|do not submit|don't submit|call it off)\b",s):
            return 'cancelled'
        if re.search(r'\b(?:human|operator|agent)\b',s): return 'handoff'
        if offered_more and s in ('no thanks','no thank you'):
            offered_more=False
            continue
        if asked and s=='no':
            rejected=True
            asked=confirmed=False
            continue
        confirmed=asked and s in ('yes','yes correct',"yes that's correct",'yes that is correct','correct',"that's right","that's correct",'yes exactly','yes that is right',"yes that's right")
        if asked and not confirmed:
            echo=re.fullmatch(rf"yes (?:(?:that's |that is )?correct )?{PAIR}(?: thank you)?",s)
            confirmed=bool(echo and (sku(echo[2]),int(echo[1]))==(product,qty))
        asked=False
        if confirmed: continue
        rejected=False
        s=re.sub(r"^(?:(?:hi|hello|actually|please|i need|i want|i'd like|i would like|(?:can|could) i (?:get|have)|(?:a )?quote for) )+",'',s)
        s=re.sub(r"^(?:thanks for your (?:greeting|help) )?(?:i'd like to request |to request |can you |could you )(?:please )?",'',s)
        s=s.removesuffix(' please')
        s=re.sub(r'^no (?=change |make it )','',s)
        if quantity_prompt:
            s={'1 5':'15','5 0':'50'}.get(s,s)
        # A multi-item request must never silently become a partial receipt.
        if (len(re.findall(rf'\b{PRODUCT}\b',s))>1 or
                re.search(r'\b(?:add|plus|also|another|as well|both items|and then)\b',s) or
                re.search(r'\band (?:the )?(?:a |an |some |\d|filter|valve)',s)):
            multiple=True
            product=qty=None
            ambiguous=False
            continue
        if multiple:
            chosen=re.fullmatch(rf'(?:only|just|keep only) {PAIR}',s)
            if not chosen: continue
            qty,product=int(chosen[1]),sku(chosen[2])
            multiple=False
            continue
        if re.fullmatch(rf'(?:change (?:it|1) to|make it) (?:the )?{Q}',s):
            ambiguous=True
            continue
        if ambiguous:
            if not re.fullmatch(rf'(?:change (?:the )?(?:quantity to {Q}(?: units?)?|model to {PRODUCT})|{PAIR})',s):
                continue
            ambiguous=False
        combined=re.fullmatch(rf'change (?:the )?model to ({PRODUCT}) and (?:the )?quantity to ({Q})(?: units?)?',s)
        reverse=re.fullmatch(rf'change (?:the )?quantity to ({Q})(?: units?)? and (?:the )?model to ({PRODUCT})',s)
        if combined or reverse:
            product,qty=(sku(combined[1]),int(combined[2])) if combined else (sku(reverse[2]),int(reverse[1]))
            continue
        s=re.sub(r'^(?:change (?:it|both) to|make it|replace it with) (?=\d+ units? of )','',s)
        if m:=re.fullmatch(rf'change (?:the )?quantity to ({Q}) units? for ({PRODUCT})(?: instead)?(?: the rest is correct)?',s):
            if product==sku(m[2]):
                qty=int(m[1])
            else:
                product=qty=None
        elif m:=re.fullmatch(rf'({Q}) (?:units? of |of |units? )?(?:the )?({PRODUCT})(?: units?)?',s):
            product,qty=sku(m[2]),int(m[1])
        elif m:=re.fullmatch(rf'(?:the )?({PRODUCT}) (?:for )?({Q}) units?',s):
            product,qty=sku(m[1]),int(m[2])
        elif quantity_prompt and re.fullmatch(Q,s):
            qty=int(s)
        elif m:=re.fullmatch(rf'(?:change (?:the )?(?:product|model) to |the product is )?({PRODUCT})',s):
            product=sku(m[1])
        elif m:=re.fullmatch(rf'(?:change (?:the )?quantity to |make it |the quantity is )?({Q}) units?',s):
            qty=int(m[1])
        elif m:=re.fullmatch(rf'change (?:the )?quantity to ({Q})',s):
            qty=int(m[1])
        else:
            product=qty=None
    if multiple: return 'multiple'
    if ambiguous: return 'ambiguous'
    if confirmed and product and qty:
        return dict(sku=product,quantity=qty,unit='each')
    return 'unverified'

def append_final(turns,role,text):
    if len(turns)>=48 or len(text)>400: raise ValueError()
    if turns and turns[-1][0]==role:
        text=turns.pop()[1]+' '+text
    if len(text)>800: raise ValueError()
    turns.append((role,text))

