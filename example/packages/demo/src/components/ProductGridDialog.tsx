import { useState } from 'react';
import { KeyboardAvoidingView, Modal, StyleSheet, View } from 'react-native';
import {
  Button,
  Card,
  CardBlock,
  shared,
  spacing,
  SwitchRow,
  TextField,
} from '@ia-example/shared';

/** The delay leaves time to open the start screen before the grid is set. */
export const PRODUCT_GRID_DELAY_SECONDS = 10;

export interface ProductGridInput {
  pzns: string[];
  /** Tests a host app that sets the grid while the start screen is open. */
  isDelayed: boolean;
}

/**
 * Asks for the PZNs of the custom product grid. Render it only while it's
 * open, so it starts with the default input each time.
 */
export function ProductGridDialog({
  onCancel,
  onSubmit,
}: {
  onCancel: () => void;
  onSubmit: (input: ProductGridInput) => void;
}) {
  const [pzns, setPzns] = useState('03464237, 00958281');
  const [isDelayed, setIsDelayed] = useState(false);

  return (
    <Modal transparent animationType="fade" onRequestClose={onCancel}>
      <KeyboardAvoidingView behavior="padding" style={styles.backdrop}>
        <Card>
          <CardBlock>
            <TextField
              label="PZNs, comma-separated"
              value={pzns}
              onChangeText={setPzns}
              autoFocus
              autoCorrect={false}
            />
          </CardBlock>
          <SwitchRow
            title={`Set after ${PRODUCT_GRID_DELAY_SECONDS} seconds`}
            description="To set the grid while the start screen is open"
            value={isDelayed}
            onValueChange={setIsDelayed}
          />
          <CardBlock>
            <View style={shared.row}>
              <Button
                title="Cancel"
                variant="secondary"
                onPress={onCancel}
                style={styles.button}
              />
              <Button
                title="OK"
                onPress={() =>
                  onSubmit({
                    pzns: pzns.split(',').map((pzn) => pzn.trim()),
                    isDelayed,
                  })
                }
                style={styles.button}
              />
            </View>
          </CardBlock>
        </Card>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    justifyContent: 'center',
    padding: spacing.xl,
    backgroundColor: 'rgba(0, 0, 0, 0.4)',
  },
  button: {
    flex: 1,
  },
});
