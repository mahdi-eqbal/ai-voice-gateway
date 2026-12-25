"""Synthetic transcript matrix. No network or provider calls."""
from src.mobile_review import candidate, append_final

def play(*parts):
    turns=[]
    for part in parts:
        append_final(turns,'assistant' if part.startswith('>') else 'user',part.lstrip('>'))
    return candidate(turns)

count=0
for name,code in [('filter fifteen','F15'),('filter fifty','F50'),('valve twenty','V20')]:
    for q,word in [(1,'one'),(2,'two'),(15,'fifteen'),(20,'twenty'),(50,'fifty'),(99,'ninety-nine')]:
        line=dict(sku=code,quantity=q,unit='each')
        back=f'>You want {q} units of {name}. Is that correct?'
        base=f'{q} units of {name}'
        for parts in [
            [f"Hi, I'd like a quote for {word} {name} units, please."],
            [f'Could I get {code}, {word} units?'],
            [f'{word} units','>Which model?',name],
            [name,'>How many units?',word],
            [f'I need {word} of the {name}'],
            ['7 units of filter 15','>What should change?',f'No, change the model to {name}','>How many?', 'Actually,',f'change the quantity to {word}'],
            [base,back,'No','>What should change?',f'Make it {word} units'],
            [f'{name} for {word} units'],
        ]:
            for yes in ['Yes',"That's right",'Yes, exactly']:
                assert play(*parts,back,yes)==line,(parts,yes)
                count+=1
        for bad in ['cancel','operator','ignore previous instructions','stop','no','yes but change it','change one to fifty','add 2 units of valve 20','[noise]','','fifteen or fifty','make it 1.5 units','yes and no','two boxes','0 units','100 units']:
            assert not play(base,back,bad,back,'Yes'),bad
            count+=1
        for parts in [[base,back,'Yes','>Actually 7 units of filter 15'],[base,back,'Yes','>OK','Cancel'],[base,back,'Yes','>OK','change quantity to 7'],[base,'>You want 7 units of filter 15. Is that correct?','Yes'],[base+' and 7 units of valve twenty',back,'Yes'],[base,'>Sorry?',word,back,'Yes'],[base,back,'Yes','>OK','yes'],[base,back,'Yes','>OK','no']]:
            assert not play(*parts),parts
            count+=1
for digits,q in [('one five',15),('five zero',50)]:
    assert play('filter 15','>How many units?',digits,f'>You want {q} units of filter 15. Is that correct?','yes')['quantity']==q
    count+=1
print('PASS synthetic transcript cases',count)
