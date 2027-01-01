# 3. Related work

Draft for Gayashan to edit. Numbers in brackets point to [section 18](18-references.md).

> **Before the final version:** this draft uses the abstracts, not the full papers. Each member opens the papers of their topic and
> confirms or corrects the text. Delete this box when all five have answered.
>
> | Topic | Member | Read and confirmed |
> |---|---|---|
> | Simulation and RQ1 | Lasal | Yes, 1 January 2027 (reported by Gayashan) |
> | RQ2 | Yasith | Yes, 1 January 2027 (reported by Gayashan) |
> | RQ3 | Gayashan | TO CONFIRM |
> | RQ4 and RQ5 | Hesara | Yes, 1 January 2027 (reported by Gayashan) |
> | RQ6 | Pasindu | Yes, 1 January 2027 (reported by Gayashan) |

## Traffic simulation

A microscopic simulation moves every vehicle separately. We use SUMO [1], which is open source. MATSim [2] is another open-source
tool and simulates people with travel plans. PTV Vissim [3] is a commercial product. These tools are much more powerful than our
application. We do not replace them. We put a small guided workflow around SUMO and add trained models and recorded data.

## Replacing slow simulations with a model (RQ1)

Testing many plans needs many simulation runs. A surrogate, also called a metamodel, is a fast model that imitates the simulation.
Osorio and Chong [4] used one to find better traffic signal plans for the city of Lausanne with few simulation runs. Gora et al. [5]
trained neural networks and gradient boosting to imitate a traffic simulation. Their models were accurate on random test cases, but
the accuracy could drop near the best signal settings. Cantatore et al. [6] built a surrogate for an urban road network.

The warning in [5] is important for us. A good average does not promise a good answer in the hard cases. For this reason we test RQ1
separately inside the trained range and at higher demand.

## Forecasting speed and flow (RQ2 and RQ5)

Many recent methods use deep learning and learn how nearby sensors influence each other. DCRNN [7] combines a graph of the roads with
a recurrent network. STGCN [8] uses convolutions on a graph. LargeST [9] is a large public dataset with 8,600 sensors in California
over five years. It was made because earlier public datasets were small and short.

We use simpler tree models: random forest [19] and gradient boosting [20]. They fit our small corridor and can be trained on a normal
laptop. We use data from PEMS-BAY [10] and LargeST [9], but only 11 stations on one freeway. Our errors must not be compared
with the published results for whole networks.

## Counting vehicles in video (RQ3)

Our method has three steps: detect, track and count. RF-DETR [11] is a detector that can be adapted to new data. It was first trained
on COCO [22], a general image dataset that has no class for three-wheelers. ByteTrack [12] connects the detections from frame to
frame. It also uses detections with a low score, which helps with partly hidden vehicles.

Roads in South Asia have a mix of vehicles that general datasets do not cover well. Chauhan et al. [14] trained detectors for vehicles
on roads in Delhi, including three-wheelers. Abeyrathne and Sivakumar [13] counted vehicles by direction in Sri Lanka, with 5,200
local images and 11 classes. For three-wheelers they report 85.8% and 98.4% for the two directions. We used only 139 labelled frames from
two clips, and another measure of error. Our results and theirs cannot be compared directly.

## Calibrating a simulation (RQ4)

Calibration changes the settings of a simulation until its results are close to real measurements. The guide of the US Federal Highway
Administration [15] gives example targets. One of them is a GEH value below 5 for more than 85% of the road links. GEH is a measure
for the difference between two traffic counts. Wang et al. [16] also calibrate SUMO with sensor data, and check if the simulation shows
the same traffic patterns. They fit the behaviour of the drivers. We fit something else: the demand and the share of traffic that leaves
the freeway. So the two results cannot be compared directly.

## Predicting taxi travel time (RQ6)

The Porto taxi data [17] was published for a competition in 2015. Lam et al. [18] took part with similar earlier trips and a combination
of models. They predicted the time of trips that had already started. Our task is different: we use only what is known before
the trip starts, and the user must give the destination.

## What is different in our project

We do not claim a new method. The value of this project is the combination: one application where recorded data, forecasts and
simulation stay separate but use the same labels, and where every model is shown next to a simple baseline, also when the baseline wins.
