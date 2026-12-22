"""Fit a small, closed-domain next-word model for optional offline narratives.
Only instructional example sentences are used. Numbers never enter training.
"""
import json
from pathlib import Path
import numpy as np
from sklearn.neural_network import MLPClassifier

corpus={
'up':['The premium rose by @change to @new.', 'The increase was @change, bringing the premium to @new.'],
'down':['The premium fell by @change to @new.', 'The decrease was @change, bringing the premium to @new.'],
'flat':['The premium stayed at @new.', 'The premium was unchanged at @new.'],
'driver':['The largest contribution came from @driver at @amount.', 'The largest step was @driver at @amount.'],
'terms':['The rating update contributed nothing to this movement.', 'All of this change came from exposure or policy selections.'],
'model':['The rating update explains the full movement.', 'Only the rating factors contributed to this change.'],
'mixed':['Rating factors contributed @rate and other changes contributed @other.', 'The rating effect was @rate, with @other from exposure and selections.'],
'severity':['The observed test flags @observed critical cases, compared with @pure on rating alone.', 'The critical count is @observed overall and @pure for rating alone.'],
'options':['Hypothetical plan @lower costs @gap less in total than @higher.', 'The lower hypothetical total is plan @lower, a difference of @gap from @higher.'],
'burden':['Against new premiums, @upA pay more under A and @upB under B.', 'Compared with the new rates, A raises @upA premiums and B raises @upB.'],
'scope':['These findings cover @count.', 'This comparison covers @count.'],
'concentration':['The largest absolute segment change was @segment at @net.', 'The segment with the largest absolute change was @segment at @net.']
}
words=sorted({'<start>'}|{w for lines in corpus.values() for line in lines for w in line.split()})
X=[]; y=[]
for j,lines in enumerate(corpus.values()):
    for text in lines:
        tokens=['<start>','<start>']+text.split()
        for a,b,w in zip(tokens,tokens[1:],tokens[2:]):
            row=np.zeros(len(corpus)+len(words)*2)
            row[j]=1
            row[len(corpus)+words.index(a)]=1
            row[len(corpus)+len(words)+words.index(b)]=1
            X.append(row)
            y.append(words.index(w))
net=MLPClassifier(hidden_layer_sizes=(24,),activation='tanh',solver='lbfgs',alpha=.002,random_state=24,max_iter=400)
net.fit(X,y)
model=dict(corpus=corpus,words=words,output=net.classes_.tolist(),
           weights=[w.round(5).tolist() for w in net.coefs_],bias=[b.round(5).tolist() for b in net.intercepts_])
Path('caption-model.json').write_text(json.dumps(model,separators=(',',':')))
