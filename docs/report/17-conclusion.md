# 17. Conclusion

All members checked it and agreed on 2 January 2027 (reported by Gayashan).

We wanted to see if one application can bring traffic video, GPS, sensors, forecasts and simulation together, and still show clearly where
every number comes from. TrafficTwin AI does this on nine pages.

The experiments taught us three things:

- **A baseline is part of the result.** In RQ1, interpolation was better than the trained model on the first dataset. Without this comparison, the model
  would look like a success.
- **An average hides the hard cases.** The errors were much larger in the morning peak (RQ2), for long taxi trips (RQ6) and for a closed road at high
  demand (RQ1). These cases matter most to a planner.
- **In RQ3, training on our own frames helped more than new settings.** Changing the settings could not teach the detector what a three-wheeler is.
  Training could. We tested this only on a later part of the same clip, so we do not know if it is also true for other roads.

The system is a research prototype. The data comes from separate places, the periods are short, and the calibrated simulation is still far from
the recorded counts. We did not test the application with traffic planners.

With more time, we would do these things next:

1. Film another road and use it only as a test for vehicle counting.
2. Add ramp traffic and a warm-up to the SR-87 simulation, and check the lanes of the two stations that became worse.
3. Add information from sensors further along the road to the speed forecast, and test another corridor.
4. Train the closure model with higher demands.
5. Ask traffic planners to use the application, and change it after their feedback.
