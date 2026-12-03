# PRACTICAL-FISA-EXAMINATION

## Application flow

1. **Input:** Read learner record from `learner.csv` who are registared.
2. **Validation:** Open the file safely and accept only csv when each record is processed.
3. **Calculations:** Count the number in the `learners.csv` file. 
4. **Storage:** Store learner's data in the `learners.csv` file.
5. **GUI/game output:** 
### Pseudocode

```
START
    OPEN learner.csv
    IF file is missing or empty THEN
        learner_count = 0
    ELSE
        READ CSV rows 
        learner_count = number_of_valid_rows
    END IF
    DISPLAY application name
    DISPLAY learner_count
END
```

### Foreseeable errors

**Missing `learners.csv`:** The program checks for this and reports 0 learner records instead of crashing.
**Invalid CSV formatting:** If a row contains an unexpected format, input validation must reject that row before calculations continue.